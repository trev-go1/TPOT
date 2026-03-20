"""Judge execution — assess trace quality via LLM and store results."""

from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import re
from datetime import datetime
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.judge_result import JudgeResult
from app.models.trace import Trace
from app.services.bedrock_client import BedrockClient

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Prompt construction
# ---------------------------------------------------------------------------

_DEFAULT_JUDGE_SYSTEM = (
    "You are an expert translation quality judge. "
    "Evaluate the translation on the given dimensions. "
    "Respond ONLY with a JSON object."
)

_DEFAULT_JUDGE_USER_TEMPLATE = """
Evaluate the following translation on these dimensions: {dimensions}.

Use the score range {score_min}–{score_max}. Use "NA" if a dimension is not applicable.

For each dimension, return a JSON object with keys "score", "label", and "why".
Also return "overall_numeric_score" (mean of numeric scores) and "pass" (true if overall >= {quality_floor}).

Source ({source_language}):
{source_text}

Translation ({target_language}):
{translated_text}

Content type: {content_type}
"""


def _build_assessment_prompt(
    trace: Trace,
    project_config: dict,
) -> tuple[str, list[dict]]:
    """Build the system prompt and messages list for the judge LLM call.

    Returns ``(system_prompt, messages)``.
    """
    dimensions = project_config.get("dimensions", ["accuracy", "fluency", "completeness"])
    score_range = project_config.get("score_range", {"min": 1, "max": 5})
    quality_floor = project_config.get("quality_floor", 3.5)

    system = project_config.get("judge_system_prompt", _DEFAULT_JUDGE_SYSTEM)

    user_text = _DEFAULT_JUDGE_USER_TEMPLATE.format(
        dimensions=", ".join(dimensions),
        score_min=score_range.get("min", 1),
        score_max=score_range.get("max", 5),
        quality_floor=quality_floor,
        source_language=trace.source_language,
        source_text=trace.source_text,
        target_language=trace.target_language,
        translated_text=trace.translated_text,
        content_type=trace.content_type,
    )

    messages = [{"role": "user", "content": [{"text": user_text}]}]
    return system, messages


# ---------------------------------------------------------------------------
# Response parsing
# ---------------------------------------------------------------------------


def parse_judge_response(
    response_text: str,
    dimensions: list[str],
) -> dict:
    """Parse LLM response text into structured dimension scores.

    Returns a dict with:
    - ``scores``: ``{dimension: {"score": int|"NA", "label": str, "why": str}}``
    - ``overall_numeric_score``: float
    - ``pass_``: bool
    - ``failing_dimensions``: list[str]
    """
    # Try to extract JSON from the response (may be wrapped in markdown fences)
    json_match = re.search(r"```(?:json)?\s*([\s\S]*?)```", response_text)
    if json_match:
        json_str = json_match.group(1).strip()
    else:
        # Try the whole response as JSON
        json_str = response_text.strip()

    try:
        parsed = json.loads(json_str)
    except json.JSONDecodeError:
        logger.warning("Failed to parse judge response as JSON, building fallback")
        # Return a minimal failure structure
        scores = {
            dim: {"score": 1, "label": "parse_error", "why": "Could not parse LLM response"}
            for dim in dimensions
        }
        return {
            "scores": scores,
            "overall_numeric_score": 1.0,
            "pass_": False,
            "failing_dimensions": list(dimensions),
        }

    scores: dict[str, dict] = {}
    numeric_scores: list[float] = []

    for dim in dimensions:
        dim_data = parsed.get(dim, {})
        if isinstance(dim_data, dict):
            raw_score = dim_data.get("score", "NA")
            label = dim_data.get("label", "")
            why = dim_data.get("why", "")
        else:
            raw_score = "NA"
            label = ""
            why = ""

        # Validate score
        if isinstance(raw_score, (int, float)) and raw_score != "NA":
            score_val = int(raw_score)
            score_val = max(1, min(5, score_val))  # clamp
            numeric_scores.append(float(score_val))
        elif raw_score == "NA" or raw_score is None:
            score_val = "NA"
        else:
            try:
                score_val = int(float(str(raw_score)))
                score_val = max(1, min(5, score_val))
                numeric_scores.append(float(score_val))
            except (ValueError, TypeError):
                score_val = "NA"

        scores[dim] = {"score": score_val, "label": label, "why": why}

    # Overall score
    if numeric_scores:
        overall = round(sum(numeric_scores) / len(numeric_scores), 2)
    else:
        overall = parsed.get("overall_numeric_score", 0.0)

    # Pass/fail — use parsed value if available, else derive from floor
    quality_floor = 3.5  # default; caller can override
    pass_ = parsed.get("pass", overall >= quality_floor)
    if isinstance(pass_, str):
        pass_ = pass_.lower() in ("true", "1", "yes")

    # Failing dimensions
    failing = [
        dim
        for dim, data in scores.items()
        if isinstance(data["score"], (int, float)) and data["score"] <= 2
    ]

    return {
        "scores": scores,
        "overall_numeric_score": overall,
        "pass_": bool(pass_),
        "failing_dimensions": failing,
    }


# ---------------------------------------------------------------------------
# Single-trace assessment
# ---------------------------------------------------------------------------


async def assess_trace(
    trace: Trace,
    project_config: dict,
    bedrock: BedrockClient,
) -> JudgeResult:
    """Construct a judge prompt, call Bedrock, and return a ``JudgeResult`` (not yet persisted)."""
    judge_model_id = project_config.get("judge_model_id", "anthropic.claude-3-haiku-20240307-v1:0")
    dimensions = project_config.get("dimensions", ["accuracy", "fluency", "completeness"])
    quality_floor = project_config.get("quality_floor", 3.5)
    prompt_version = project_config.get("assessment_prompt_version", "v1")

    system, messages = _build_assessment_prompt(trace, project_config)

    # Call LLM
    response = await bedrock.invoke(
        model_id=judge_model_id,
        messages=messages,
        system=system,
    )

    # Parse
    parsed = parse_judge_response(response["text"], dimensions)
    # Override pass_ with project-specific floor
    parsed["pass_"] = parsed["overall_numeric_score"] >= quality_floor

    # Compute cost
    pricing = project_config.get("model_pricing", {})
    cost = BedrockClient.calculate_cost(
        judge_model_id, response["input_tokens"], response["output_tokens"], pricing
    )

    prompt_hash = hashlib.sha256(system.encode()).hexdigest()[:16]

    result = JudgeResult(
        judge_result_id=str(uuid4()),
        trace_id=trace.trace_id,
        project_id=trace.project_id,
        timestamp=datetime.utcnow(),
        assessment_prompt_version=prompt_version,
        assessment_prompt_hash=prompt_hash,
        judge_model_id=judge_model_id,
        judge_input_token_count=response["input_tokens"],
        judge_output_token_count=response["output_tokens"],
        judge_latency_ms=response["latency_ms"],
        judge_cost_usd=cost,
        scores=parsed["scores"],
        overall_numeric_score=parsed["overall_numeric_score"],
        pass_=parsed["pass_"],
        failing_dimensions=parsed["failing_dimensions"],
        # Denormalized from trace
        source_language=trace.source_language,
        target_language=trace.target_language,
        content_type=trace.content_type,
        system_prompt_version=trace.system_prompt_version,
        user_prompt_version=trace.user_prompt_version,
    )

    return result


# ---------------------------------------------------------------------------
# Batch assessment
# ---------------------------------------------------------------------------


async def batch_assess(
    db: AsyncSession,
    project_id: str,
    trace_ids: list[str],
    prompt_version: str,
    bedrock: BedrockClient,
) -> str:
    """Fetch traces, assess them concurrently (max 5), and persist results.

    Returns a job ID for tracking.
    """
    job_id = str(uuid4())
    logger.info("batch_assess started job=%s traces=%d", job_id, len(trace_ids))

    # Load project config
    from app.models.project import Project

    proj_result = await db.execute(select(Project).where(Project.id == project_id))
    project = proj_result.scalar_one_or_none()
    if project is None:
        raise ValueError(f"Project {project_id} not found")

    project_config = project.config or {}
    project_config["assessment_prompt_version"] = prompt_version

    # Load traces
    stmt = select(Trace).where(
        Trace.project_id == project_id,
        Trace.trace_id.in_(trace_ids),
    )
    result = await db.execute(stmt)
    traces = list(result.scalars().all())

    if not traces:
        logger.warning("batch_assess: no traces found for provided IDs")
        return job_id

    # Concurrent assessment with semaphore
    semaphore = asyncio.Semaphore(5)
    results: list[JudgeResult] = []

    async def _assess_one(trace: Trace) -> JudgeResult | None:
        async with semaphore:
            try:
                return await assess_trace(trace, project_config, bedrock)
            except Exception:
                logger.exception("Failed to assess trace %s", trace.trace_id)
                return None

    tasks = [_assess_one(t) for t in traces]
    completed = await asyncio.gather(*tasks)

    for jr in completed:
        if jr is not None:
            results.append(jr)
            db.add(jr)

    await db.flush()
    logger.info(
        "batch_assess job=%s completed: %d/%d assessed",
        job_id,
        len(results),
        len(traces),
    )
    return job_id
