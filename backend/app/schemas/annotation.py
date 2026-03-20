"""Pydantic schemas for Annotation CRUD operations."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict


# --- Nested value objects ---


class HumanScore(BaseModel):
    """A single human-assigned dimension score (for calibration against the judge)."""

    score: int
    why: str = ""


# --- Request schemas ---


class AnnotationCreate(BaseModel):
    """Payload for POST /api/v1/projects/{project_id}/annotations."""

    trace_id: str
    judge_result_id: str | None = None
    comment: str | None = None
    labels: list[str] = []
    human_scores: dict[str, HumanScore] = {}


class AnnotationUpdate(BaseModel):
    """Payload for PATCH /api/v1/projects/{project_id}/annotations/{annotation_id}."""

    comment: str | None = None
    labels: list[str] | None = None
    human_scores: dict[str, HumanScore] | None = None


# --- Response schemas ---


class AnnotationResponse(BaseModel):
    """Full annotation record returned from the API."""

    model_config = ConfigDict(from_attributes=True)

    annotation_id: str
    project_id: str
    trace_id: str
    judge_result_id: str | None = None
    created_at: datetime
    updated_at: datetime | None = None
    annotator: str
    comment: str | None = None
    labels: list[str] = []
    human_scores: dict[str, HumanScore] | None = None
    tdd_run_id: str | None = None
    tdd_trace_type: str | None = None


class AnnotationListResponse(BaseModel):
    """Paginated list of annotations."""

    total: int
    annotations: list[AnnotationResponse]
