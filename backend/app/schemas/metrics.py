"""Pydantic schemas for aggregated quality metrics."""

from __future__ import annotations

from pydantic import BaseModel


class MetricAggregation(BaseModel):
    """A single aggregated metric bucket (e.g. per-language, per-dimension)."""

    language: str | None = None
    content_type: str | None = None
    dimension: str | None = None
    mean: float
    median: float
    count: int
    distribution: dict[str, int]  # score value -> count


class MetricsResponse(BaseModel):
    """Response for GET /api/v1/projects/{project_id}/metrics."""

    aggregations: list[MetricAggregation]
