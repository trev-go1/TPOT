"""Judge batch assessment and results query routes."""

from datetime import datetime, timezone
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_project
from app.database import get_db
from app.models.judge_result import JudgeResult
from app.models.project import Project
from app.schemas.judge import JudgeBatchRequest, JudgeBatchResponse
from app.schemas.judge_result import JudgeResultCreate, JudgeResultListResponse, JudgeResultResponse

router = APIRouter()


@router.post(
    "/projects/{project_id}/judge/batch",
    response_model=JudgeBatchResponse,
    status_code=202,
)
async def judge_batch(
    project_id: str,
    body: JudgeBatchRequest,
    db: AsyncSession = Depends(get_db),
    project: Project = Depends(get_project),
):
    """Accept a batch judge request. Returns 202 with a job_id.

    For now, just creates the job record. Actual judge execution is Phase 2.
    """
    job_id = str(uuid4())
    # Phase 2: create a JudgeJob record and enqueue the work.
    # For now, return the job reference immediately.
    return JudgeBatchResponse(
        job_id=job_id,
        status_url=f"/api/v1/projects/{project_id}/judge/jobs/{job_id}",
    )


@router.post(
    "/projects/{project_id}/judge-results",
    status_code=201,
)
async def create_judge_result(
    project_id: str,
    body: JudgeResultCreate,
    db: AsyncSession = Depends(get_db),
    project: Project = Depends(get_project),
):
    """Create a single judge result (used for seeding and direct ingestion)."""
    judge_result = JudgeResult(
        judge_result_id=str(uuid4()),
        trace_id=body.trace_id,
        project_id=project_id,
        timestamp=datetime.now(timezone.utc),
        assessment_prompt_version=body.assessment_prompt_version,
        assessment_prompt_hash=body.assessment_prompt_hash,
        judge_model_id=body.judge_model_id,
        judge_input_token_count=body.judge_input_token_count,
        judge_output_token_count=body.judge_output_token_count,
        judge_latency_ms=body.judge_latency_ms,
        judge_cost_usd=body.judge_cost_usd,
        scores={k: v.model_dump() for k, v in body.scores.items()},
        overall_numeric_score=body.overall_numeric_score,
        pass_=body.pass_result,
        failing_dimensions=body.failing_dimensions,
        source_language=body.source_language,
        target_language=body.target_language,
        content_type=body.content_type,
        system_prompt_version=body.system_prompt_version,
        user_prompt_version=body.user_prompt_version,
    )
    db.add(judge_result)
    await db.flush()
    return {"judge_result_id": judge_result.judge_result_id}


@router.get(
    "/projects/{project_id}/judge-results",
    response_model=JudgeResultListResponse,
)
async def list_judge_results(
    project_id: str,
    language: str | None = Query(None, description="Filter by target_language"),
    content_type: str | None = Query(None, description="Filter by content_type"),
    dimension: str | None = Query(None, description="Filter by dimension (scores key)"),
    min_score: float | None = Query(None, description="Minimum overall_numeric_score"),
    max_score: float | None = Query(None, description="Maximum overall_numeric_score"),
    limit: int = Query(50, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
    project: Project = Depends(get_project),
):
    """Query judge results with optional filters."""
    query = select(JudgeResult).where(JudgeResult.project_id == project_id)
    count_query = (
        select(func.count())
        .select_from(JudgeResult)
        .where(JudgeResult.project_id == project_id)
    )

    if language is not None:
        query = query.where(JudgeResult.target_language == language)
        count_query = count_query.where(JudgeResult.target_language == language)
    if content_type is not None:
        query = query.where(JudgeResult.content_type == content_type)
        count_query = count_query.where(JudgeResult.content_type == content_type)
    if min_score is not None:
        query = query.where(JudgeResult.overall_numeric_score >= min_score)
        count_query = count_query.where(JudgeResult.overall_numeric_score >= min_score)
    if max_score is not None:
        query = query.where(JudgeResult.overall_numeric_score <= max_score)
        count_query = count_query.where(JudgeResult.overall_numeric_score <= max_score)

    # Dimension filter: since scores is JSON, we need to handle this in Python
    # for SQLite. If dimension is provided, we fetch all matching rows and filter.
    # For a production DB (Postgres), we'd use JSON operators.

    total_result = await db.execute(count_query)
    total = total_result.scalar()

    query = query.order_by(JudgeResult.timestamp.desc()).limit(limit).offset(offset)
    result = await db.execute(query)
    results = result.scalars().all()

    # Post-filter by dimension if needed (Python-side for SQLite)
    if dimension is not None:
        results = [r for r in results if dimension in (r.scores or {})]
        total = len(results)  # Recount after filtering

    return JudgeResultListResponse(
        total=total,
        results=[JudgeResultResponse.model_validate(r) for r in results],
    )


@router.get(
    "/projects/{project_id}/judge-results/{judge_result_id}",
    response_model=JudgeResultResponse,
)
async def get_judge_result(
    project_id: str,
    judge_result_id: str,
    db: AsyncSession = Depends(get_db),
    project: Project = Depends(get_project),
):
    """Get a single judge result."""
    result = await db.execute(
        select(JudgeResult).where(
            JudgeResult.judge_result_id == judge_result_id,
            JudgeResult.project_id == project_id,
        )
    )
    judge_result = result.scalar_one_or_none()
    if judge_result is None:
        raise HTTPException(
            status_code=404, detail=f"JudgeResult {judge_result_id} not found"
        )
    return judge_result
