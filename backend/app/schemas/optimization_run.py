"""Pydantic schemas for OptimizationRun lifecycle."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict


# --- Nested value objects ---


class OptimizationFilters(BaseModel):
    """Filters constraining which traces are included in an optimization run."""

    languages: list[str] | None = None
    content_types: list[str] | None = None
    date_range: dict | None = None  # {"from": ..., "to": ...}


class IterationResult(BaseModel):
    """Outcome of a single optimization iteration."""

    iteration: int
    issue_report_id: str | None = None
    draft_id: str | None = None
    comparison_id: str | None = None
    status: str  # e.g. complete, running, failed
    outcome: str | None = None  # improved|plateau|regressed


# --- Request schemas ---


class OptimizationRunCreate(BaseModel):
    """Payload for POST /api/v1/projects/{project_id}/optimization-runs."""

    filters: OptimizationFilters
    max_iterations: int = 5
    auto_pr: bool = False
    cost_cap: float | None = None


# --- Response schemas ---


class OptimizationRunResponse(BaseModel):
    """Full optimization run returned from the API."""

    model_config = ConfigDict(from_attributes=True)

    run_id: str
    project_id: str
    created_at: datetime
    status: str
    trigger: str
    triggered_by: str
    filters: OptimizationFilters | None = None
    max_iterations: int
    min_sample_size: int
    significance_threshold: float
    improvement_plateau_threshold: float
    iterations: list[IterationResult] | None = None
    final_comparison_id: str | None = None
    pr_url: str | None = None
    completed_at: datetime | None = None
    error_message: str | None = None


class OptimizationRunListResponse(BaseModel):
    """Paginated list of optimization runs."""

    total: int
    runs: list[OptimizationRunResponse]
