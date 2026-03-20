"""Pydantic schemas for PromptDraft records."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class PromptDraftResponse(BaseModel):
    """Full prompt draft record returned from the API."""

    model_config = ConfigDict(from_attributes=True)

    draft_id: str
    created_at: datetime
    iteration: int
    optimization_run_id: str
    issue_report_id: str | None = None
    prompt_type: str
    content_type: str
    base_version: str
    draft_content: str
    changes_made: list
    rationale: str


class PromptDraftListResponse(BaseModel):
    """Paginated list of prompt drafts."""

    drafts: list[PromptDraftResponse]
