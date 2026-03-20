"""Trace ingestion, querying, and detail retrieval."""

from __future__ import annotations

import logging
from datetime import datetime
from uuid import uuid4

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.trace import Trace
from app.models.judge_result import JudgeResult
from app.models.annotation import Annotation
from app.schemas.trace import TraceCreate

logger = logging.getLogger(__name__)


async def ingest_trace(
    db: AsyncSession,
    project_id: str,
    data: TraceCreate,
) -> str:
    """Create a new trace record and return its ``trace_id``.

    The trace_id is generated server-side as a UUID.
    """
    trace_id = str(uuid4())

    trace = Trace(
        trace_id=trace_id,
        project_id=project_id,
        timestamp=data.timestamp,
        request_id=data.request_id,
        source=data.source,
        source_text=data.source_text,
        source_language=data.source_language,
        target_language=data.target_language,
        content_type=data.content_type,
        system_prompt_version=data.system_prompt_version,
        user_prompt_version=data.user_prompt_version,
        system_prompt_hash=data.system_prompt_hash,
        user_prompt_hash=data.user_prompt_hash,
        model_id=data.model_id,
        model_parameters=data.model_parameters,
        translated_text=data.translated_text,
        content_provider=data.content_provider,
        lo_id=data.lo_id,
        input_token_count=data.input_token_count,
        output_token_count=data.output_token_count,
        latency_ms=data.latency_ms,
        cost_usd=data.cost_usd,
        prompt_modules=(
            [m.model_dump() for m in data.prompt_modules]
            if data.prompt_modules
            else None
        ),
        optimization_run_id=data.optimization_run_id,
        draft_id=data.draft_id,
    )

    db.add(trace)
    await db.flush()
    logger.info("Ingested trace %s for project %s", trace_id, project_id)
    return trace_id


async def query_traces(
    db: AsyncSession,
    project_id: str,
    *,
    source: str | None = None,
    source_language: str | None = None,
    target_language: str | None = None,
    content_type: str | None = None,
    model_id: str | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    optimization_run_id: str | None = None,
    draft_id: str | None = None,
    offset: int = 0,
    limit: int = 50,
) -> tuple[int, list[Trace]]:
    """Query traces with optional filters. Returns ``(total_count, traces)``."""
    base = select(Trace).where(Trace.project_id == project_id)

    if source is not None:
        base = base.where(Trace.source == source)
    if source_language is not None:
        base = base.where(Trace.source_language == source_language)
    if target_language is not None:
        base = base.where(Trace.target_language == target_language)
    if content_type is not None:
        base = base.where(Trace.content_type == content_type)
    if model_id is not None:
        base = base.where(Trace.model_id == model_id)
    if date_from is not None:
        base = base.where(Trace.timestamp >= date_from)
    if date_to is not None:
        base = base.where(Trace.timestamp <= date_to)
    if optimization_run_id is not None:
        base = base.where(Trace.optimization_run_id == optimization_run_id)
    if draft_id is not None:
        base = base.where(Trace.draft_id == draft_id)

    # Total count
    count_stmt = select(func.count()).select_from(base.subquery())
    total = (await db.execute(count_stmt)).scalar_one()

    # Paginated rows
    rows_stmt = base.order_by(Trace.timestamp.desc()).offset(offset).limit(limit)
    result = await db.execute(rows_stmt)
    traces = list(result.scalars().all())

    return total, traces


async def get_trace_with_details(
    db: AsyncSession,
    project_id: str,
    trace_id: str,
) -> dict | None:
    """Fetch a single trace with its judge result and annotations.

    Returns a dict with keys ``trace``, ``judge_result``, ``annotations``
    or ``None`` if the trace does not exist in the given project.
    """
    stmt = (
        select(Trace)
        .where(Trace.project_id == project_id, Trace.trace_id == trace_id)
        .options(
            selectinload(Trace.judge_result),
            selectinload(Trace.annotations),
        )
    )
    result = await db.execute(stmt)
    trace = result.scalar_one_or_none()
    if trace is None:
        return None

    return {
        "trace": trace,
        "judge_result": trace.judge_result,
        "annotations": list(trace.annotations),
    }
