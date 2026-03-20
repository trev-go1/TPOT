"""Aggregated quality metrics routes."""

from collections import defaultdict
from datetime import date, datetime
from statistics import mean, median

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_project
from app.database import get_db
from app.models.judge_result import JudgeResult
from app.models.project import Project
from app.schemas.metrics import MetricAggregation, MetricsResponse

router = APIRouter()


@router.get(
    "/projects/{project_id}/metrics",
    response_model=MetricsResponse,
)
async def get_metrics(
    project_id: str,
    group_by: str = Query(
        "language",
        description="Comma-separated grouping dimensions: language, dimension, content_type",
    ),
    since: date | None = Query(None, description="From date (inclusive)"),
    until: date | None = Query(None, description="Until date (inclusive)"),
    db: AsyncSession = Depends(get_db),
    project: Project = Depends(get_project),
):
    """Aggregated quality metrics computed from JudgeResult records.

    Groups by requested dimensions and computes mean, median, count,
    and score distribution for each bucket. Aggregation is performed
    in Python since SQLite JSON support is limited.
    """
    # Parse group_by dimensions
    group_dims = [g.strip() for g in group_by.split(",") if g.strip()]
    valid_dims = {"language", "dimension", "content_type"}
    group_dims = [g for g in group_dims if g in valid_dims]
    if not group_dims:
        group_dims = ["language"]

    # Build query
    query = select(JudgeResult).where(JudgeResult.project_id == project_id)
    if since is not None:
        since_dt = datetime.combine(since, datetime.min.time())
        query = query.where(JudgeResult.timestamp >= since_dt)
    if until is not None:
        until_dt = datetime.combine(until, datetime.max.time())
        query = query.where(JudgeResult.timestamp <= until_dt)

    result = await db.execute(query)
    judge_results = result.scalars().all()

    # Build aggregation buckets
    # If "dimension" is in group_dims, we need to explode each JudgeResult's
    # scores dict into per-dimension rows.
    buckets: dict[tuple, list[float]] = defaultdict(list)

    for jr in judge_results:
        if "dimension" in group_dims:
            # Explode scores into per-dimension entries
            scores = jr.scores or {}
            for dim_name, dim_data in scores.items():
                # Extract numeric score from the dimension data
                if isinstance(dim_data, dict):
                    score_val = dim_data.get("score")
                else:
                    score_val = dim_data
                # Skip NA scores
                if score_val == "NA" or score_val is None:
                    continue
                try:
                    score_float = float(score_val)
                except (TypeError, ValueError):
                    continue

                key_parts = []
                for dim in group_dims:
                    if dim == "language":
                        key_parts.append(("language", jr.target_language))
                    elif dim == "dimension":
                        key_parts.append(("dimension", dim_name))
                    elif dim == "content_type":
                        key_parts.append(("content_type", jr.content_type))
                buckets[tuple(key_parts)].append(score_float)
        else:
            # Use overall_numeric_score
            key_parts = []
            for dim in group_dims:
                if dim == "language":
                    key_parts.append(("language", jr.target_language))
                elif dim == "content_type":
                    key_parts.append(("content_type", jr.content_type))
            buckets[tuple(key_parts)].append(jr.overall_numeric_score)

    # Build response aggregations
    aggregations = []
    for key, scores in sorted(buckets.items()):
        group = dict(key)

        # Build distribution (score value -> count)
        dist: dict[str, int] = defaultdict(int)
        for s in scores:
            dist[str(int(round(s)))] += 1

        aggregations.append(
            MetricAggregation(
                language=group.get("language"),
                content_type=group.get("content_type"),
                dimension=group.get("dimension"),
                mean=round(mean(scores), 2),
                median=round(median(scores), 2),
                count=len(scores),
                distribution=dict(dist),
            )
        )

    return MetricsResponse(aggregations=aggregations)
