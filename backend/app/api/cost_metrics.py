"""Cost and speed metrics routes."""

from collections import defaultdict
from datetime import date, datetime

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_project
from app.database import get_db
from app.models.judge_result import JudgeResult
from app.models.project import Project
from app.models.trace import Trace
from app.schemas.cost_metrics import CostAggregation, CostMetricsResponse

router = APIRouter()


@router.get(
    "/projects/{project_id}/cost-metrics",
    response_model=CostMetricsResponse,
)
async def get_cost_metrics(
    project_id: str,
    group_by: str = Query(
        "model_id",
        description="Comma-separated grouping: model_id, step",
    ),
    since: date | None = Query(None, description="From date (inclusive)"),
    until: date | None = Query(None, description="Until date (inclusive)"),
    db: AsyncSession = Depends(get_db),
    project: Project = Depends(get_project),
):
    """Aggregated cost and speed metrics.

    Combines data from Trace (translation step) and JudgeResult (judge step)
    to build per-model, per-step aggregations.
    """
    group_dims = [g.strip() for g in group_by.split(",") if g.strip()]

    # --- Gather translation step data from Trace ---
    trace_query = select(Trace).where(Trace.project_id == project_id)
    if since is not None:
        since_dt = datetime.combine(since, datetime.min.time())
        trace_query = trace_query.where(Trace.timestamp >= since_dt)
    if until is not None:
        until_dt = datetime.combine(until, datetime.max.time())
        trace_query = trace_query.where(Trace.timestamp <= until_dt)

    trace_result = await db.execute(trace_query)
    traces = trace_result.scalars().all()

    # --- Gather judge step data from JudgeResult ---
    jr_query = select(JudgeResult).where(JudgeResult.project_id == project_id)
    if since is not None:
        jr_query = jr_query.where(JudgeResult.timestamp >= since_dt)
    if until is not None:
        jr_query = jr_query.where(JudgeResult.timestamp <= until_dt)

    jr_result = await db.execute(jr_query)
    judge_results = jr_result.scalars().all()

    # --- Build aggregation buckets ---
    # Key: (model_id, step) or subset depending on group_by
    BucketData = dict[str, list]
    buckets: dict[tuple, BucketData] = defaultdict(
        lambda: {
            "input_tokens": [],
            "output_tokens": [],
            "costs": [],
            "latencies": [],
        }
    )

    for t in traces:
        key_parts = []
        if "model_id" in group_dims:
            key_parts.append(("model_id", t.model_id or "unknown"))
        if "step" in group_dims:
            key_parts.append(("step", "translation"))
        key = tuple(key_parts)
        buckets[key]["input_tokens"].append(t.input_token_count or 0)
        buckets[key]["output_tokens"].append(t.output_token_count or 0)
        buckets[key]["costs"].append(t.cost_usd or 0.0)
        if t.latency_ms is not None:
            buckets[key]["latencies"].append(t.latency_ms)

    for jr in judge_results:
        key_parts = []
        if "model_id" in group_dims:
            key_parts.append(("model_id", jr.judge_model_id or "unknown"))
        if "step" in group_dims:
            key_parts.append(("step", "judge"))
        key = tuple(key_parts)
        buckets[key]["input_tokens"].append(jr.judge_input_token_count or 0)
        buckets[key]["output_tokens"].append(jr.judge_output_token_count or 0)
        buckets[key]["costs"].append(jr.judge_cost_usd or 0.0)
        if jr.judge_latency_ms is not None:
            buckets[key]["latencies"].append(jr.judge_latency_ms)

    # --- Compute aggregations ---
    aggregations = []
    for key, data in sorted(buckets.items()):
        group = dict(key)
        latencies = sorted(data["latencies"])
        call_count = max(len(data["input_tokens"]), 1)

        avg_lat = round(sum(latencies) / len(latencies), 1) if latencies else 0.0
        p50_lat = _percentile(latencies, 50)
        p95_lat = _percentile(latencies, 95)

        aggregations.append(
            CostAggregation(
                model_id=group.get("model_id", "all"),
                step=group.get("step", "all"),
                total_input_tokens=sum(data["input_tokens"]),
                total_output_tokens=sum(data["output_tokens"]),
                total_cost_usd=round(sum(data["costs"]), 4),
                avg_latency_ms=avg_lat,
                p50_latency_ms=p50_lat,
                p95_latency_ms=p95_lat,
                call_count=call_count,
            )
        )

    return CostMetricsResponse(aggregations=aggregations)


def _percentile(sorted_values: list[float], pct: float) -> float:
    """Compute a percentile from a pre-sorted list."""
    if not sorted_values:
        return 0.0
    k = (len(sorted_values) - 1) * (pct / 100.0)
    f = int(k)
    c = f + 1
    if c >= len(sorted_values):
        return float(sorted_values[-1])
    d0 = sorted_values[f] * (c - k)
    d1 = sorted_values[c] * (k - f)
    return round(d0 + d1, 1)
