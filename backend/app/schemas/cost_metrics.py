"""Pydantic schemas for cost and speed metrics."""

from __future__ import annotations

from pydantic import BaseModel


class CostAggregation(BaseModel):
    """A single cost/speed aggregation bucket (per model + step)."""

    model_id: str
    step: str  # translation|judge|sandbox_replay
    total_input_tokens: int
    total_output_tokens: int
    total_cost_usd: float
    avg_latency_ms: float
    p50_latency_ms: float
    p95_latency_ms: float
    call_count: int


class CostMetricsResponse(BaseModel):
    """Response for GET /api/v1/projects/{project_id}/cost-metrics."""

    aggregations: list[CostAggregation]
