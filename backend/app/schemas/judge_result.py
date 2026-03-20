"""Pydantic schemas for JudgeResult records and batch assessment."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict


# --- Nested value objects ---


class DimensionScore(BaseModel):
    """Score for a single judge dimension.

    ``score`` is an int (1-5) or the string ``"NA"`` when the dimension is
    not applicable.
    """

    score: int | str  # int for 1-5, str for "NA"
    label: str
    why: str


# --- Request schemas ---


class JudgeBatchRequest(BaseModel):
    """Payload for POST /api/v1/projects/{project_id}/judge/batch."""

    trace_ids: list[str]
    assessment_prompt_version: str = "v22"


class JudgeResultCreate(BaseModel):
    """Payload for POST /api/v1/projects/{project_id}/judge-results."""

    trace_id: str
    assessment_prompt_version: str = "v22"
    assessment_prompt_hash: str | None = None
    judge_model_id: str
    judge_input_token_count: int | None = None
    judge_output_token_count: int | None = None
    judge_latency_ms: int | None = None
    judge_cost_usd: float | None = None
    scores: dict[str, DimensionScore]
    overall_numeric_score: float
    pass_result: bool
    failing_dimensions: list[str] = []
    source_language: str
    target_language: str
    content_type: str
    system_prompt_version: str | None = None
    user_prompt_version: str | None = None


# --- Response schemas ---


class JudgeResultResponse(BaseModel):
    """Full judge result returned from the API."""

    model_config = ConfigDict(from_attributes=True)

    judge_result_id: str
    trace_id: str
    project_id: str
    timestamp: datetime
    assessment_prompt_version: str
    assessment_prompt_hash: str | None = None
    judge_model_id: str
    judge_input_token_count: int | None = None
    judge_output_token_count: int | None = None
    judge_latency_ms: int | None = None
    judge_cost_usd: float | None = None
    scores: dict[str, DimensionScore]
    overall_numeric_score: float
    pass_: bool  # mapped from column "pass"
    failing_dimensions: list[str]
    # Denormalized fields
    source_language: str
    target_language: str
    content_type: str
    system_prompt_version: str | None = None
    user_prompt_version: str | None = None


class JudgeBatchResponse(BaseModel):
    """Acknowledgement for an async batch assessment job."""

    job_id: str
    status_url: str


class JudgeResultListResponse(BaseModel):
    """Paginated list of judge results."""

    total: int
    results: list[JudgeResultResponse]
