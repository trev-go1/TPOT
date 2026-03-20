"""Pydantic schemas for ModelSweep operations."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict


# --- Request schemas ---


class ModelSweepCreate(BaseModel):
    """Payload for POST /api/v1/projects/{project_id}/model-sweeps."""

    models: list[str]
    filters: dict | None = None
    sample_size: int = 100
    quality_floor: float = 3.5
    judge_model_id: str | None = None


# --- Response schemas ---


class ModelSweepResponse(BaseModel):
    """Full model sweep record returned from the API."""

    model_config = ConfigDict(from_attributes=True)

    sweep_id: str
    project_id: str
    created_at: datetime
    status: str  # pending|running|complete|failed
    sample_size: int
    content_types: list[str]
    languages: list[str]
    baseline_model_id: str
    models: list  # JSON array of per-model result objects
    recommendation: dict | None = None
    completed_at: datetime | None = None
    error_message: str | None = None
