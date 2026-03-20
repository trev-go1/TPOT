"""Pydantic schemas for IssueReport records."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict


# --- Nested value objects ---


class RepresentativeExample(BaseModel):
    """A single trace example illustrating an issue."""

    trace_id: str
    source_snippet: str
    translated_snippet: str
    judge_score: int
    judge_why: str


class Issue(BaseModel):
    """A single quality issue within a report."""

    issue_id: str
    severity: str  # high|medium|low
    frequency: float  # fraction of traces exhibiting this issue
    dimension: str
    affected_languages: list[str]
    affected_content_types: list[str]
    description: str
    representative_examples: list[RepresentativeExample]
    suggested_prompt_area: str  # system_prompt|user_prompt|glossary|language_rules
    current_prompt_version: dict


# --- Response schemas ---


class IssueReportResponse(BaseModel):
    """Full issue report returned from the API."""

    model_config = ConfigDict(from_attributes=True)

    issue_report_id: str
    project_id: str
    created_at: datetime
    trace_date_range: dict  # {"from": ..., "to": ...}
    total_traces_analyzed: int
    issues: list[Issue]
