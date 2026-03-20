"""Trace ingestion, query, and exploration routes."""

from datetime import date, datetime
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import get_project
from app.database import get_db
from app.models.annotation import Annotation
from app.models.judge_result import JudgeResult
from app.models.project import Project
from app.models.trace import Trace
from app.schemas.trace import (
    TraceCreate,
    TraceExploreItem,
    TraceExploreResponse,
    TraceListResponse,
    TraceResponse,
)

router = APIRouter()


@router.post(
    "/projects/{project_id}/traces",
    status_code=201,
)
async def ingest_trace(
    project_id: str,
    body: TraceCreate,
    db: AsyncSession = Depends(get_db),
    project: Project = Depends(get_project),
):
    """Ingest a single trace for a project."""
    trace_id = str(uuid4())
    trace = Trace(
        trace_id=trace_id,
        project_id=project_id,
        **body.model_dump(),
    )
    db.add(trace)
    await db.flush()
    return {"trace_id": trace_id}


@router.get(
    "/projects/{project_id}/traces",
    response_model=TraceListResponse,
)
async def query_traces(
    project_id: str,
    language: str | None = Query(None, description="Filter by target_language"),
    content_type: str | None = Query(None, description="Filter by content_type"),
    source: str | None = Query(None, description="Filter by source"),
    since: date | None = Query(None, description="Traces from this date (inclusive)"),
    until: date | None = Query(None, description="Traces until this date (inclusive)"),
    limit: int = Query(50, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
    project: Project = Depends(get_project),
):
    """Query traces with optional filters."""
    # Build the base query
    query = select(Trace).where(Trace.project_id == project_id)
    count_query = select(func.count()).select_from(Trace).where(Trace.project_id == project_id)

    # Apply optional filters
    if language is not None:
        query = query.where(Trace.target_language == language)
        count_query = count_query.where(Trace.target_language == language)
    if content_type is not None:
        query = query.where(Trace.content_type == content_type)
        count_query = count_query.where(Trace.content_type == content_type)
    if source is not None:
        query = query.where(Trace.source == source)
        count_query = count_query.where(Trace.source == source)
    if since is not None:
        since_dt = datetime.combine(since, datetime.min.time())
        query = query.where(Trace.timestamp >= since_dt)
        count_query = count_query.where(Trace.timestamp >= since_dt)
    if until is not None:
        until_dt = datetime.combine(until, datetime.max.time())
        query = query.where(Trace.timestamp <= until_dt)
        count_query = count_query.where(Trace.timestamp <= until_dt)

    # Get total count
    total_result = await db.execute(count_query)
    total = total_result.scalar()

    # Get paginated results
    query = query.order_by(Trace.timestamp.desc()).limit(limit).offset(offset)
    result = await db.execute(query)
    traces = result.scalars().all()

    return TraceListResponse(
        total=total,
        traces=[TraceResponse.model_validate(t) for t in traces],
    )


@router.get(
    "/projects/{project_id}/traces/explore",
    response_model=TraceExploreResponse,
)
async def explore_traces(
    project_id: str,
    language: str | None = Query(None),
    content_type: str | None = Query(None),
    source: str | None = Query(None),
    since: date | None = Query(None),
    until: date | None = Query(None),
    min_score: float | None = Query(None, description="Minimum overall_numeric_score"),
    max_score: float | None = Query(None, description="Maximum overall_numeric_score"),
    label: str | None = Query(None, description="Filter by annotation label"),
    has_annotations: bool | None = Query(None, description="Only traces with annotations"),
    search: str | None = Query(None, description="Full-text search in source/translated text"),
    limit: int = Query(50, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
    project: Project = Depends(get_project),
):
    """Trace explorer with joined judge results and annotations."""
    # Build the base query with eager-loaded relationships
    query = (
        select(Trace)
        .where(Trace.project_id == project_id)
        .options(
            selectinload(Trace.judge_result),
            selectinload(Trace.annotations),
        )
    )

    # Apply trace-level filters
    if language is not None:
        query = query.where(Trace.target_language == language)
    if content_type is not None:
        query = query.where(Trace.content_type == content_type)
    if source is not None:
        query = query.where(Trace.source == source)
    if since is not None:
        since_dt = datetime.combine(since, datetime.min.time())
        query = query.where(Trace.timestamp >= since_dt)
    if until is not None:
        until_dt = datetime.combine(until, datetime.max.time())
        query = query.where(Trace.timestamp <= until_dt)

    # Score filters require joining with JudgeResult
    if min_score is not None or max_score is not None:
        query = query.join(JudgeResult, Trace.trace_id == JudgeResult.trace_id)
        if min_score is not None:
            query = query.where(JudgeResult.overall_numeric_score >= min_score)
        if max_score is not None:
            query = query.where(JudgeResult.overall_numeric_score <= max_score)

    # Label filter requires joining with Annotation
    if label is not None:
        # SQLite JSON containment: filter annotations that include this label
        query = query.join(
            Annotation, Trace.trace_id == Annotation.trace_id, isouter=False
        ).where(Annotation.labels.contains(label))

    # has_annotations filter
    if has_annotations is True:
        # Subquery to check existence of annotations
        ann_exists = (
            select(Annotation.trace_id)
            .where(Annotation.trace_id == Trace.trace_id)
            .correlate(Trace)
            .exists()
        )
        query = query.where(ann_exists)
    elif has_annotations is False:
        ann_exists = (
            select(Annotation.trace_id)
            .where(Annotation.trace_id == Trace.trace_id)
            .correlate(Trace)
            .exists()
        )
        query = query.where(~ann_exists)

    # Full-text search (LIKE-based for SQLite)
    if search is not None:
        search_pattern = f"%{search}%"
        query = query.where(
            Trace.source_text.ilike(search_pattern)
            | Trace.translated_text.ilike(search_pattern)
        )

    # Count total (before pagination) — use a subquery for accurate count with joins
    count_subq = query.with_only_columns(Trace.trace_id).distinct().subquery()
    count_query = select(func.count()).select_from(count_subq)
    total_result = await db.execute(count_query)
    total = total_result.scalar()

    # Apply ordering and pagination
    query = query.order_by(Trace.timestamp.desc()).limit(limit).offset(offset)
    result = await db.execute(query)
    traces = result.unique().scalars().all()

    # Build explore items
    items = []
    for trace in traces:
        item = TraceExploreItem.model_validate(trace)
        item.annotation_count = len(trace.annotations) if trace.annotations else 0
        items.append(item)

    return TraceExploreResponse(total=total, traces=items)


@router.get(
    "/projects/{project_id}/traces/{trace_id}",
    response_model=TraceResponse,
)
async def get_trace(
    project_id: str,
    trace_id: str,
    db: AsyncSession = Depends(get_db),
    project: Project = Depends(get_project),
):
    """Get a single trace with full detail."""
    result = await db.execute(
        select(Trace).where(
            Trace.trace_id == trace_id,
            Trace.project_id == project_id,
        )
    )
    trace = result.scalar_one_or_none()
    if trace is None:
        raise HTTPException(status_code=404, detail=f"Trace {trace_id} not found")
    return trace
