"""Orchestrator for the full prompt-optimization loop (PRD Section 6.3).

Steps:
1. Query judge results for the project
2. Run Issue Identifier
3. Loop: Improve prompt -> Replay traces -> Judge sandbox -> Compare -> Decide
4. Select best draft
5. Update run status at each step
"""

from __future__ import annotations

import logging
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.judge_result import JudgeResult
from app.models.optimization_run import OptimizationRun
from app.models.project import Project
from app.models.trace import Trace
from app.services.bedrock_client import BedrockClient
from app.services.comparative_assessor import compare
from app.services.issue_identifier import identify_issues
from app.services.judge_service import assess_trace
from app.services.prompt_improver import improve_prompt
from app.services.sandbox_replayer import replay_traces

logger = logging.getLogger(__name__)


async def _update_run_status(
    db: AsyncSession,
    run: OptimizationRun,
    status: str,
    error_message: str | None = None,
) -> None:
    """Update run status and flush."""
    run.status = status
    if error_message:
        run.error_message = error_message
    await db.flush()


async def run_optimization(
    db: AsyncSession,
    run_id: str,
    project_id: str,
    bedrock: BedrockClient,
) -> None:
    """Execute the full optimisation loop.

    This is a long-running coroutine meant to be wrapped in a background task.
    It updates the ``OptimizationRun`` row at each stage.
    """
    # Load the run and project
    run_result = await db.execute(
        select(OptimizationRun).where(OptimizationRun.run_id == run_id)
    )
    run = run_result.scalar_one_or_none()
    if run is None:
        logger.error("OptimizationRun %s not found", run_id)
        return

    proj_result = await db.execute(select(Project).where(Project.id == project_id))
    project = proj_result.scalar_one_or_none()
    if project is None:
        await _update_run_status(db, run, "failed", f"Project {project_id} not found")
        return

    project_config = project.config or {}
    dimensions = project_config.get("dimensions", ["accuracy", "fluency", "completeness"])
    quality_floor = project_config.get("quality_floor", 3.5)
    max_iterations = run.max_iterations
    plateau_threshold = run.improvement_plateau_threshold
    significance_threshold = run.significance_threshold
    filters = run.filters or {}

    try:
        # ------------------------------------------------------------------
        # Step 1: Analyse current quality
        # ------------------------------------------------------------------
        await _update_run_status(db, run, "analyzing")

        issue_report = await identify_issues(db, project_id, filters, project_config)

        if not issue_report.issues:
            logger.info("No issues found — nothing to optimise for run %s", run_id)
            run.iterations = [
                {
                    "iteration": 0,
                    "issue_report_id": issue_report.issue_report_id,
                    "status": "complete",
                    "outcome": "plateau",
                }
            ]
            await _update_run_status(db, run, "complete")
            run.completed_at = datetime.utcnow()
            await db.flush()
            return

        # Fetch a representative sample of production traces for replay
        trace_stmt = (
            select(Trace)
            .where(Trace.project_id == project_id, Trace.source == "production")
            .order_by(Trace.timestamp.desc())
            .limit(run.min_sample_size)
        )
        trace_result = await db.execute(trace_stmt)
        replay_sample = list(trace_result.scalars().all())

        if not replay_sample:
            await _update_run_status(
                db, run, "failed", "No production traces available for replay"
            )
            return

        # Load production judge results for the sample (for comparison)
        prod_trace_ids = [t.trace_id for t in replay_sample]
        prod_jr_stmt = select(JudgeResult).where(
            JudgeResult.project_id == project_id,
            JudgeResult.trace_id.in_(prod_trace_ids),
        )
        prod_jr_result = await db.execute(prod_jr_stmt)
        production_results = list(prod_jr_result.scalars().all())

        # Get current prompt text (simplified: use a placeholder if not configured)
        current_prompt = project_config.get("current_system_prompt", "")
        if not current_prompt and project_config.get("judge_prompt_path"):
            current_prompt = f"[Prompt from {project_config['judge_prompt_path']}]"

        # ------------------------------------------------------------------
        # Step 2-N: Iteration loop
        # ------------------------------------------------------------------
        iterations: list[dict] = []
        best_draft = None
        best_comparison = None
        previous_improvement = None

        await _update_run_status(db, run, "improving")

        for iteration_num in range(1, max_iterations + 1):
            logger.info("Optimization run %s — iteration %d", run_id, iteration_num)

            iter_result: dict = {
                "iteration": iteration_num,
                "issue_report_id": issue_report.issue_report_id,
                "status": "running",
                "outcome": None,
            }

            # --- Improve prompt ---
            improve_config = {
                **project_config,
                "optimization_run_id": run_id,
                "iteration": iteration_num,
                "issue_report_id": issue_report.issue_report_id,
            }
            draft = await improve_prompt(
                current_prompt,
                {"issues": issue_report.issues},
                improve_config,
                bedrock,
            )
            db.add(draft)
            await db.flush()
            iter_result["draft_id"] = draft.draft_id

            # --- Replay traces with new prompt ---
            await _update_run_status(db, run, "replaying")
            draft_dict = {
                "draft_content": draft.draft_content,
                "draft_id": draft.draft_id,
                "base_version": draft.base_version,
            }
            sandbox_trace_ids = await replay_traces(
                db, replay_sample, draft_dict, project_config, bedrock, run_id
            )

            # --- Judge sandbox traces ---
            sandbox_stmt = select(Trace).where(
                Trace.trace_id.in_(sandbox_trace_ids)
            )
            sandbox_result = await db.execute(sandbox_stmt)
            sandbox_traces = list(sandbox_result.scalars().all())

            sandbox_judge_results: list[JudgeResult] = []
            for st in sandbox_traces:
                try:
                    jr = await assess_trace(st, project_config, bedrock)
                    db.add(jr)
                    sandbox_judge_results.append(jr)
                except Exception:
                    logger.exception("Failed to judge sandbox trace %s", st.trace_id)

            await db.flush()

            # --- Compare ---
            await _update_run_status(db, run, "comparing")
            comparison = compare(
                production_results,
                sandbox_judge_results,
                dimensions,
                significance_threshold,
            )
            iter_result["comparison_id"] = comparison["comparison_id"]
            iter_result["outcome"] = comparison["overall_decision"]
            iter_result["status"] = "complete"

            iterations.append(iter_result)
            run.iterations = iterations
            await db.flush()

            # --- Decide: continue or stop ---
            if comparison["overall_decision"] == "regressed":
                logger.info("Iteration %d regressed — stopping", iteration_num)
                break

            if comparison["overall_decision"] == "improved":
                best_draft = draft
                best_comparison = comparison

                # Plateau detection: check if improvement is marginal
                if previous_improvement is not None:
                    # Compare delta of overall means
                    current_delta = sum(
                        d.get("sandbox_mean", 0) - d.get("prod_mean", 0)
                        for d in comparison.get("dimension_results", [])
                    )
                    if abs(current_delta - previous_improvement) < plateau_threshold:
                        logger.info(
                            "Improvement plateau detected at iteration %d",
                            iteration_num,
                        )
                        break

                previous_improvement = sum(
                    d.get("sandbox_mean", 0) - d.get("prod_mean", 0)
                    for d in comparison.get("dimension_results", [])
                )

                # Update current prompt for next iteration
                current_prompt = draft.draft_content

                # Re-identify issues for next round
                issue_report = await identify_issues(
                    db, project_id, filters, project_config
                )
            else:
                # Plateau on first try
                logger.info("No improvement at iteration %d — plateau", iteration_num)
                break

        # ------------------------------------------------------------------
        # Final: update run
        # ------------------------------------------------------------------
        if best_comparison:
            run.final_comparison_id = best_comparison["comparison_id"]

        run.completed_at = datetime.utcnow()
        await _update_run_status(db, run, "complete")

        logger.info(
            "Optimization run %s complete: %d iterations, decision=%s",
            run_id,
            len(iterations),
            best_comparison["overall_decision"] if best_comparison else "no_improvement",
        )

    except Exception as exc:
        logger.exception("Optimization run %s failed", run_id)
        await _update_run_status(db, run, "failed", str(exc))
