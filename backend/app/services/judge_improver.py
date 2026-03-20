"""TDD-style judge improvement — iteratively refines the judge prompt (PRD Section 6.5).

Algorithm:
1. Verify current judge misses coded failure traces
2. Loop: improve judge prompt -> test against failures -> test against passing -> decide
3. Broader corpus validation
"""

from __future__ import annotations

import json
import logging
import re
from datetime import datetime
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.judge_result import JudgeResult
from app.models.judge_tdd import JudgeTDDRun
from app.models.project import Project
from app.models.trace import Trace
from app.services.bedrock_client import BedrockClient
from app.services.judge_service import assess_trace, parse_judge_response

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Meta-prompt for judge improvement
# ---------------------------------------------------------------------------

_JUDGE_IMPROVER_SYSTEM = """\
You are an expert at designing quality assessment prompts for translation systems.
You will be given:
1. The current judge prompt that evaluates translations.
2. Failure cases the judge should catch but currently misses.
3. Passing cases the judge should continue to score correctly.

Your task: revise the judge prompt so it catches the failures without
introducing false positives on the passing cases.

Respond with a JSON object containing:
- "revised_judge_prompt": the full revised judge prompt text
- "changes_made": description of what you changed
- "reasoning": why these changes should fix the failures
"""

_JUDGE_IMPROVER_USER_TEMPLATE = """\
## Current Judge Prompt
```
{current_prompt}
```

## Bug Description
{bug_description}

## Failure Cases (judge should flag these, but currently misses)
{failures_json}

## Passing Cases (judge should continue scoring correctly)
{passing_json}

## Instructions
Revise the judge prompt to detect the failures above. Do NOT break scoring
for the passing cases.
"""


async def _run_judge_on_trace(
    trace: Trace,
    project_config: dict,
    bedrock: BedrockClient,
) -> JudgeResult:
    """Run the judge on a single trace and return the result."""
    return await assess_trace(trace, project_config, bedrock)


async def run_judge_tdd(
    db: AsyncSession,
    tdd_run_id: str,
    project_id: str,
    bedrock: BedrockClient,
) -> None:
    """Execute the TDD judge improvement loop.

    This is a long-running coroutine meant to be wrapped in a background task.
    """
    # Load run and project
    run_result = await db.execute(
        select(JudgeTDDRun).where(JudgeTDDRun.tdd_run_id == tdd_run_id)
    )
    run = run_result.scalar_one_or_none()
    if run is None:
        logger.error("JudgeTDDRun %s not found", tdd_run_id)
        return

    proj_result = await db.execute(select(Project).where(Project.id == project_id))
    project = proj_result.scalar_one_or_none()
    if project is None:
        run.status = "failed"
        run.error_message = f"Project {project_id} not found"
        await db.flush()
        return

    project_config = project.config or {}
    dimensions = project_config.get("dimensions", ["accuracy", "fluency", "completeness"])
    max_iterations = run.max_iterations

    try:
        run.status = "iterating_judge"
        await db.flush()

        # Load coded traces
        failure_trace_ids = [f["trace_id"] for f in (run.coded_failure_traces or [])]
        passing_trace_ids = [p["trace_id"] for p in (run.coded_passing_traces or [])]

        all_trace_ids = failure_trace_ids + passing_trace_ids
        trace_stmt = select(Trace).where(Trace.trace_id.in_(all_trace_ids))
        trace_result = await db.execute(trace_stmt)
        all_traces = {t.trace_id: t for t in trace_result.scalars().all()}

        failure_traces = [all_traces[tid] for tid in failure_trace_ids if tid in all_traces]
        passing_traces = [all_traces[tid] for tid in passing_trace_ids if tid in all_traces]

        if not failure_traces:
            run.status = "failed"
            run.error_message = "No coded failure traces found"
            await db.flush()
            return

        # Build coded expectations for easy lookup
        failure_expectations: dict[str, dict] = {}
        for f in (run.coded_failure_traces or []):
            failure_expectations[f["trace_id"]] = {
                "expected_dimension": f.get("expected_dimension", ""),
                "expected_max_score": f.get("expected_max_score", 2),
            }

        passing_expectations: dict[str, dict] = {}
        for p in (run.coded_passing_traces or []):
            passing_expectations[p["trace_id"]] = {
                "expected_min_score": p.get("expected_min_score", 4),
            }

        # Get current judge prompt
        current_judge_prompt = project_config.get("judge_system_prompt", "")
        judge_model_id = project_config.get("judge_model_id", "anthropic.claude-3-haiku-20240307-v1:0")
        improver_model_id = project_config.get(
            "improver_model_id", judge_model_id
        )

        iterations: list[dict] = []

        # --- Step 1: Verify current judge misses the failures ---
        logger.info("TDD run %s: verifying current judge misses failures", tdd_run_id)
        initial_detection_count = 0
        for trace in failure_traces:
            jr = await _run_judge_on_trace(trace, project_config, bedrock)
            exp = failure_expectations.get(trace.trace_id, {})
            dim = exp.get("expected_dimension", "")
            max_score = exp.get("expected_max_score", 2)

            dim_score = (jr.scores or {}).get(dim, {})
            actual_score = dim_score.get("score", 5) if isinstance(dim_score, dict) else 5
            if isinstance(actual_score, (int, float)) and actual_score <= max_score:
                initial_detection_count += 1

        initial_detection_rate = (
            initial_detection_count / len(failure_traces) if failure_traces else 0
        )
        logger.info(
            "TDD run %s: initial detection rate = %.2f (%d/%d)",
            tdd_run_id,
            initial_detection_rate,
            initial_detection_count,
            len(failure_traces),
        )

        # --- Step 2: Iteration loop ---
        best_judge_prompt = current_judge_prompt
        best_detection_rate = initial_detection_rate
        best_false_positive_rate = 0.0

        for iteration_num in range(1, max_iterations + 1):
            logger.info("TDD run %s: iteration %d", tdd_run_id, iteration_num)

            iter_result: dict = {
                "iteration": iteration_num,
                "status": "running",
                "detection_rate": 0.0,
                "false_positive_rate": 0.0,
            }

            # --- Improve judge prompt via LLM ---
            failures_json = json.dumps(
                [
                    {
                        "trace_id": f["trace_id"],
                        "expected_dimension": f.get("expected_dimension"),
                        "expected_max_score": f.get("expected_max_score"),
                        "failure_description": f.get("failure_description", ""),
                    }
                    for f in (run.coded_failure_traces or [])
                ],
                indent=2,
            )
            passing_json = json.dumps(
                [
                    {
                        "trace_id": p["trace_id"],
                        "expected_min_score": p.get("expected_min_score"),
                        "description": p.get("description", ""),
                    }
                    for p in (run.coded_passing_traces or [])
                ],
                indent=2,
            )

            user_text = _JUDGE_IMPROVER_USER_TEMPLATE.format(
                current_prompt=best_judge_prompt,
                bug_description=run.bug_description,
                failures_json=failures_json,
                passing_json=passing_json,
            )

            messages = [{"role": "user", "content": [{"text": user_text}]}]
            response = await bedrock.invoke(
                model_id=improver_model_id,
                messages=messages,
                system=_JUDGE_IMPROVER_SYSTEM,
                max_tokens=8192,
            )

            # Parse response
            resp_text = response["text"]
            json_match = re.search(r"```(?:json)?\s*([\s\S]*?)```", resp_text)
            json_str = json_match.group(1).strip() if json_match else resp_text.strip()

            try:
                parsed = json.loads(json_str)
            except json.JSONDecodeError:
                logger.warning("Failed to parse judge improver response")
                iter_result["status"] = "parse_error"
                iterations.append(iter_result)
                continue

            candidate_prompt = parsed.get("revised_judge_prompt", best_judge_prompt)
            iter_result["changes_made"] = parsed.get("changes_made", "")

            # --- Test against failure traces ---
            test_config = {**project_config, "judge_system_prompt": candidate_prompt}
            detection_count = 0
            for trace in failure_traces:
                jr = await _run_judge_on_trace(trace, test_config, bedrock)
                exp = failure_expectations.get(trace.trace_id, {})
                dim = exp.get("expected_dimension", "")
                max_score = exp.get("expected_max_score", 2)

                dim_score = (jr.scores or {}).get(dim, {})
                actual_score = dim_score.get("score", 5) if isinstance(dim_score, dict) else 5
                if isinstance(actual_score, (int, float)) and actual_score <= max_score:
                    detection_count += 1

            detection_rate = detection_count / len(failure_traces) if failure_traces else 0
            iter_result["detection_rate"] = round(detection_rate, 3)

            # --- Test against passing traces ---
            false_positive_count = 0
            for trace in passing_traces:
                jr = await _run_judge_on_trace(trace, test_config, bedrock)
                exp = passing_expectations.get(trace.trace_id, {})
                min_score = exp.get("expected_min_score", 4)

                overall = jr.overall_numeric_score
                if overall < min_score:
                    false_positive_count += 1

            false_positive_rate = (
                false_positive_count / len(passing_traces) if passing_traces else 0
            )
            iter_result["false_positive_rate"] = round(false_positive_rate, 3)

            # --- Decide ---
            if detection_rate > best_detection_rate and false_positive_rate <= 0.10:
                best_judge_prompt = candidate_prompt
                best_detection_rate = detection_rate
                best_false_positive_rate = false_positive_rate
                iter_result["status"] = "improved"
            elif detection_rate >= 1.0 and false_positive_rate <= 0.05:
                best_judge_prompt = candidate_prompt
                best_detection_rate = detection_rate
                best_false_positive_rate = false_positive_rate
                iter_result["status"] = "complete"
                iterations.append(iter_result)
                break
            else:
                iter_result["status"] = "no_improvement"

            iterations.append(iter_result)
            run.iterations = iterations
            await db.flush()

        # --- Step 3: Broader corpus validation ---
        run.status = "validating"
        await db.flush()

        # Validate against a broader set of traces (latest 50 production traces)
        broader_stmt = (
            select(Trace)
            .where(Trace.project_id == project_id, Trace.source == "production")
            .order_by(Trace.timestamp.desc())
            .limit(50)
        )
        broader_result = await db.execute(broader_stmt)
        broader_traces = list(broader_result.scalars().all())

        validation_config = {**project_config, "judge_system_prompt": best_judge_prompt}
        validation_failures = 0
        for trace in broader_traces[:20]:  # Limit for performance
            try:
                jr = await _run_judge_on_trace(trace, validation_config, bedrock)
                db.add(jr)
            except Exception:
                validation_failures += 1

        await db.flush()

        # --- Finalise ---
        run.iterations = iterations
        run.final_judge_version = f"tdd-{tdd_run_id[:8]}"
        run.final_detection_rate = best_detection_rate
        run.final_false_positive_rate = best_false_positive_rate
        run.status = "complete"
        run.completed_at = datetime.utcnow()
        await db.flush()

        logger.info(
            "Judge TDD run %s complete: detection=%.2f, FP=%.2f, iterations=%d",
            tdd_run_id,
            best_detection_rate,
            best_false_positive_rate,
            len(iterations),
        )

    except Exception as exc:
        logger.exception("Judge TDD run %s failed", tdd_run_id)
        run.status = "failed"
        run.error_message = str(exc)
        await db.flush()
