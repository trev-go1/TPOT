"""Pydantic schemas for JudgeTDD (test-driven judge improvement) workflows."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict


# --- Nested value objects ---


class CodedFailureTrace(BaseModel):
    """A trace that exhibits a bug the judge should detect."""

    trace_id: str
    expected_dimension: str  # which dimension should catch this
    expected_max_score: int  # judge should score <= this
    failure_description: str


class CodedPassingTrace(BaseModel):
    """A control trace that the judge should continue to score correctly."""

    trace_id: str
    expected_min_score: int  # judge should still score >= this
    description: str


# --- Request schemas ---


class JudgeTDDCreate(BaseModel):
    """Payload for POST /api/v1/projects/{project_id}/judge-tdd."""

    bug_description: str
    bug_category: str  # language_specific_rules|dimension_gap|scoring_criteria|new_dimension
    coded_failure_traces: list[CodedFailureTrace]
    coded_passing_traces: list[CodedPassingTrace]
    max_iterations: int = 5
    auto_pr: bool = False


class TraceCodeRequest(BaseModel):
    """Payload for POST /api/v1/traces/{trace_id}/code — tag a trace for TDD."""

    tdd_run_id: str
    type: str  # failure|passing
    expected_dimension: str | None = None
    expected_score_bound: int
    description: str


# --- Response schemas ---


class JudgeTDDResponse(BaseModel):
    """Full JudgeTDDRun record returned from the API."""

    model_config = ConfigDict(from_attributes=True)

    tdd_run_id: str
    project_id: str
    created_at: datetime
    status: str  # coding_traces|iterating_judge|validating|complete|failed
    triggered_by: str
    bug_description: str
    bug_category: str
    coded_failure_traces: list[CodedFailureTrace]
    coded_passing_traces: list[CodedPassingTrace]
    iterations: list  # JSON array of iteration objects
    max_iterations: int
    final_judge_version: str | None = None
    final_detection_rate: float | None = None
    final_false_positive_rate: float | None = None
    pr_url: str | None = None
    completed_at: datetime | None = None
    error_message: str | None = None
