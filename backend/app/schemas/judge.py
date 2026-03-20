"""Judge batch-job schemas (thin wrapper; result schemas live in judge_result.py)."""

from pydantic import BaseModel


class JudgeBatchRequest(BaseModel):
    """Payload for POST /api/v1/projects/{project_id}/judge/batch."""

    trace_ids: list[str]
    assessment_prompt_version: str = "v22"


class JudgeBatchResponse(BaseModel):
    """Acknowledgement for an async batch assessment job."""

    job_id: str
    status_url: str
