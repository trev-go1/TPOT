"""Pydantic schemas for Trace ingestion, querying, and exploration."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.schemas.annotation import AnnotationResponse
from app.schemas.judge_result import JudgeResultResponse


# --- Nested value objects ---


class PromptModule(BaseModel):
    """Composable prompt module metadata (Phase 7)."""

    module_type: str
    module_id: str
    module_hash: str


# --- Request schemas ---


class TraceCreate(BaseModel):
    """Payload for POST /api/v1/projects/{project_id}/traces.

    ``trace_id`` is auto-generated and ``project_id`` comes from the path,
    so neither is included here.
    """

    timestamp: datetime
    request_id: str | None = None
    source: str  # production|sandbox|sweep
    source_text: str
    source_language: str
    target_language: str
    content_type: str  # text|vtt|json_ui|po|xliff
    system_prompt_version: str | None = None
    user_prompt_version: str | None = None
    system_prompt_hash: str | None = None
    user_prompt_hash: str | None = None
    model_id: str | None = None
    model_parameters: dict | None = None
    translated_text: str
    content_provider: str | None = None
    lo_id: str | None = None
    input_token_count: int | None = None
    output_token_count: int | None = None
    latency_ms: int | None = None
    cost_usd: float | None = None
    prompt_modules: list[PromptModule] | None = None
    optimization_run_id: str | None = None
    draft_id: str | None = None


# --- Response schemas ---


class TraceResponse(BaseModel):
    """Full trace record returned from the API."""

    model_config = ConfigDict(from_attributes=True)

    trace_id: str
    project_id: str
    timestamp: datetime
    request_id: str | None = None
    source: str
    source_text: str
    source_language: str
    target_language: str
    content_type: str
    system_prompt_version: str | None = None
    user_prompt_version: str | None = None
    system_prompt_hash: str | None = None
    user_prompt_hash: str | None = None
    model_id: str | None = None
    model_parameters: dict | None = None
    translated_text: str
    content_provider: str | None = None
    lo_id: str | None = None
    input_token_count: int | None = None
    output_token_count: int | None = None
    latency_ms: int | None = None
    cost_usd: float | None = None
    prompt_modules: list[PromptModule] | None = None
    optimization_run_id: str | None = None
    draft_id: str | None = None


class TraceListResponse(BaseModel):
    """Paginated list of traces."""

    total: int
    traces: list[TraceResponse]


class TraceExploreItem(TraceResponse):
    """Trace with inline judge result and annotations for the trace explorer."""

    judge_result: JudgeResultResponse | None = None
    annotations: list[AnnotationResponse] = []
    annotation_count: int = 0


class TraceExploreResponse(BaseModel):
    """Paginated response for GET /api/v1/projects/{project_id}/traces/explore."""

    total: int
    traces: list[TraceExploreItem]
