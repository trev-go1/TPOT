"""Model comparison sweep — evaluates multiple LLMs on the same traces (PRD Section 6.4).

For each candidate model:
1. Replay traces using that model
2. Judge each replayed trace
3. Compute quality / cost / speed metrics
4. Compare vs the baseline
5. Recommendation: filter by quality_floor, rank by cost
"""

from __future__ import annotations

import asyncio
import logging
from datetime import datetime
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.judge_result import JudgeResult
from app.models.model_sweep import ModelSweep
from app.models.project import Project
from app.models.trace import Trace
from app.services.bedrock_client import BedrockClient
from app.services.judge_service import assess_trace

logger = logging.getLogger(__name__)


async def _replay_with_model(
    db: AsyncSession,
    trace: Trace,
    model_id: str,
    project_config: dict,
    bedrock: BedrockClient,
    sweep_id: str,
) -> Trace | None:
    """Replay a single trace with a specific model. Returns the new Trace or None."""
    try:
        system_prompt = project_config.get("current_system_prompt", "")
        messages = [
            {
                "role": "user",
                "content": [
                    {
                        "text": (
                            f"Translate the following {trace.content_type} "
                            f"from {trace.source_language} to {trace.target_language}:\n\n"
                            f"{trace.source_text}"
                        )
                    }
                ],
            }
        ]

        response = await bedrock.invoke(
            model_id=model_id,
            messages=messages,
            system=system_prompt,
        )

        pricing = project_config.get("model_pricing", {})
        cost = BedrockClient.calculate_cost(
            model_id, response["input_tokens"], response["output_tokens"], pricing
        )

        sweep_trace = Trace(
            trace_id=str(uuid4()),
            project_id=trace.project_id,
            timestamp=datetime.utcnow(),
            request_id=trace.request_id,
            source="sweep",
            source_text=trace.source_text,
            source_language=trace.source_language,
            target_language=trace.target_language,
            content_type=trace.content_type,
            system_prompt_version=trace.system_prompt_version,
            user_prompt_version=trace.user_prompt_version,
            model_id=model_id,
            model_parameters=trace.model_parameters,
            translated_text=response["text"],
            content_provider=trace.content_provider,
            lo_id=trace.lo_id,
            input_token_count=response["input_tokens"],
            output_token_count=response["output_tokens"],
            latency_ms=response["latency_ms"],
            cost_usd=cost,
        )
        db.add(sweep_trace)
        return sweep_trace

    except Exception:
        logger.exception(
            "Failed to replay trace %s with model %s", trace.trace_id, model_id
        )
        return None


async def run_sweep(
    db: AsyncSession,
    sweep_id: str,
    project_id: str,
    bedrock: BedrockClient,
) -> None:
    """Execute a model sweep.

    This is a long-running coroutine meant to be wrapped in a background task.
    """
    # Load sweep and project
    sweep_result = await db.execute(
        select(ModelSweep).where(ModelSweep.sweep_id == sweep_id)
    )
    sweep = sweep_result.scalar_one_or_none()
    if sweep is None:
        logger.error("ModelSweep %s not found", sweep_id)
        return

    proj_result = await db.execute(select(Project).where(Project.id == project_id))
    project = proj_result.scalar_one_or_none()
    if project is None:
        sweep.status = "failed"
        sweep.error_message = f"Project {project_id} not found"
        await db.flush()
        return

    project_config = project.config or {}
    dimensions = project_config.get("dimensions", ["accuracy", "fluency", "completeness"])
    quality_floor = project_config.get("quality_floor", 3.5)

    try:
        sweep.status = "running"
        await db.flush()

        # Get sample production traces
        sample_stmt = (
            select(Trace)
            .where(
                Trace.project_id == project_id,
                Trace.source == "production",
            )
            .order_by(Trace.timestamp.desc())
            .limit(sweep.sample_size)
        )
        sample_result = await db.execute(sample_stmt)
        sample_traces = list(sample_result.scalars().all())

        if not sample_traces:
            sweep.status = "failed"
            sweep.error_message = "No production traces available"
            await db.flush()
            return

        candidate_models = [m for m in (sweep.models or []) if isinstance(m, str)]
        if not candidate_models:
            # Models may have been pre-populated as dicts (result objects);
            # in that case, extract model_id from each.
            candidate_models = [
                m.get("model_id", m) if isinstance(m, dict) else str(m)
                for m in (sweep.models or [])
            ]

        model_results: list[dict] = []
        semaphore = asyncio.Semaphore(3)

        # --- Baseline: judge existing production traces ---
        baseline_model_id = sweep.baseline_model_id
        baseline_jr_stmt = select(JudgeResult).where(
            JudgeResult.project_id == project_id,
            JudgeResult.trace_id.in_([t.trace_id for t in sample_traces]),
        )
        baseline_jr_result = await db.execute(baseline_jr_stmt)
        baseline_judge_results = list(baseline_jr_result.scalars().all())

        baseline_scores = [jr.overall_numeric_score for jr in baseline_judge_results]
        baseline_mean = (
            sum(baseline_scores) / len(baseline_scores) if baseline_scores else 0.0
        )
        baseline_costs = [jr.judge_cost_usd or 0 for jr in baseline_judge_results]
        baseline_latencies = [jr.judge_latency_ms or 0 for jr in baseline_judge_results]

        model_results.append(
            {
                "model_id": baseline_model_id,
                "is_baseline": True,
                "mean_quality": round(baseline_mean, 3),
                "total_cost_usd": round(sum(baseline_costs), 4),
                "avg_latency_ms": (
                    round(sum(baseline_latencies) / len(baseline_latencies), 1)
                    if baseline_latencies
                    else 0
                ),
                "n_traces": len(baseline_judge_results),
                "meets_quality_floor": baseline_mean >= quality_floor,
            }
        )

        # --- Candidate models ---
        for model_id in candidate_models:
            if model_id == baseline_model_id:
                continue

            logger.info("Sweep %s: evaluating model %s", sweep_id, model_id)

            # Replay all sample traces with this model
            replay_tasks = []
            for trace in sample_traces:

                async def _replay(t: Trace = trace, mid: str = model_id) -> Trace | None:
                    async with semaphore:
                        return await _replay_with_model(
                            db, t, mid, project_config, bedrock, sweep_id
                        )

                replay_tasks.append(_replay())

            replayed_traces_raw = await asyncio.gather(*replay_tasks)
            replayed_traces = [t for t in replayed_traces_raw if t is not None]
            await db.flush()

            # Judge each replayed trace
            judge_results: list[JudgeResult] = []
            for st in replayed_traces:
                try:
                    jr = await assess_trace(st, project_config, bedrock)
                    db.add(jr)
                    judge_results.append(jr)
                except Exception:
                    logger.exception(
                        "Failed to judge sweep trace %s for model %s",
                        st.trace_id,
                        model_id,
                    )

            await db.flush()

            # Compute metrics
            scores = [jr.overall_numeric_score for jr in judge_results]
            mean_quality = sum(scores) / len(scores) if scores else 0.0
            costs = [jr.judge_cost_usd or 0 for jr in judge_results]
            latencies = [jr.judge_latency_ms or 0 for jr in judge_results]

            model_results.append(
                {
                    "model_id": model_id,
                    "is_baseline": False,
                    "mean_quality": round(mean_quality, 3),
                    "total_cost_usd": round(sum(costs), 4),
                    "avg_latency_ms": (
                        round(sum(latencies) / len(latencies), 1) if latencies else 0
                    ),
                    "n_traces": len(judge_results),
                    "meets_quality_floor": mean_quality >= quality_floor,
                }
            )

        # --- Recommendation logic ---
        # Filter candidates that meet quality_floor, rank by cost (ascending)
        qualifying = [
            m for m in model_results if m["meets_quality_floor"] and not m["is_baseline"]
        ]
        qualifying.sort(key=lambda m: m["total_cost_usd"])

        recommendation: dict | None = None
        if qualifying:
            best = qualifying[0]
            recommendation = {
                "recommended_model_id": best["model_id"],
                "reason": (
                    f"Meets quality floor ({best['mean_quality']:.2f} >= {quality_floor}) "
                    f"at lowest cost (${best['total_cost_usd']:.4f})"
                ),
                "quality_delta_vs_baseline": round(
                    best["mean_quality"] - baseline_mean, 3
                ),
                "cost_delta_vs_baseline": round(
                    best["total_cost_usd"] - sum(baseline_costs), 4
                ),
            }

        sweep.models = model_results
        sweep.recommendation = recommendation
        sweep.status = "complete"
        sweep.completed_at = datetime.utcnow()
        await db.flush()

        logger.info(
            "Model sweep %s complete: %d models evaluated, recommendation=%s",
            sweep_id,
            len(model_results),
            recommendation.get("recommended_model_id") if recommendation else "none",
        )

    except Exception as exc:
        logger.exception("Model sweep %s failed", sweep_id)
        sweep.status = "failed"
        sweep.error_message = str(exc)
        await db.flush()
