"""Judge TDD (test-driven development) routes."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_project
from app.database import get_db
from app.models.annotation import Annotation
from app.models.judge_tdd import JudgeTDDRun
from app.models.project import Project
from app.models.trace import Trace
from app.schemas.judge_tdd import (
    JudgeTDDCreate,
    JudgeTDDResponse,
    TraceCodeRequest,
)

router = APIRouter()


@router.post(
    "/projects/{project_id}/judge-tdd",
    response_model=JudgeTDDResponse,
    status_code=202,
)
async def create_tdd_run(
    project_id: str,
    body: JudgeTDDCreate,
    db: AsyncSession = Depends(get_db),
    project: Project = Depends(get_project),
):
    """Create a Judge TDD run. Returns 202 — actual iteration is async."""
    tdd_run = JudgeTDDRun(
        project_id=project_id,
        status="coding_traces",
        triggered_by="system",
        bug_description=body.bug_description,
        bug_category=body.bug_category,
        coded_failure_traces=[t.model_dump() for t in body.coded_failure_traces],
        coded_passing_traces=[t.model_dump() for t in body.coded_passing_traces],
        max_iterations=body.max_iterations,
    )
    db.add(tdd_run)
    await db.flush()
    return tdd_run


@router.get(
    "/projects/{project_id}/judge-tdd/{tdd_run_id}",
    response_model=JudgeTDDResponse,
)
async def get_tdd_run(
    project_id: str,
    tdd_run_id: str,
    db: AsyncSession = Depends(get_db),
    project: Project = Depends(get_project),
):
    """Get Judge TDD run status and detail."""
    result = await db.execute(
        select(JudgeTDDRun).where(
            JudgeTDDRun.tdd_run_id == tdd_run_id,
            JudgeTDDRun.project_id == project_id,
        )
    )
    tdd_run = result.scalar_one_or_none()
    if tdd_run is None:
        raise HTTPException(
            status_code=404, detail=f"JudgeTDDRun {tdd_run_id} not found"
        )
    return tdd_run


@router.post(
    "/projects/{project_id}/traces/{trace_id}/code",
    status_code=201,
)
async def code_trace_for_tdd(
    project_id: str,
    trace_id: str,
    body: TraceCodeRequest,
    db: AsyncSession = Depends(get_db),
    project: Project = Depends(get_project),
):
    """Code a trace as exhibiting (or not) a bug for TDD.

    Creates an annotation on the trace linking it to the TDD run,
    and updates the TDD run's coded trace lists.
    """
    # Verify trace exists
    trace_result = await db.execute(
        select(Trace).where(
            Trace.trace_id == trace_id,
            Trace.project_id == project_id,
        )
    )
    trace = trace_result.scalar_one_or_none()
    if trace is None:
        raise HTTPException(status_code=404, detail=f"Trace {trace_id} not found")

    # Verify TDD run exists
    tdd_result = await db.execute(
        select(JudgeTDDRun).where(
            JudgeTDDRun.tdd_run_id == body.tdd_run_id,
            JudgeTDDRun.project_id == project_id,
        )
    )
    tdd_run = tdd_result.scalar_one_or_none()
    if tdd_run is None:
        raise HTTPException(
            status_code=404, detail=f"JudgeTDDRun {body.tdd_run_id} not found"
        )

    # Create an annotation linking the trace to this TDD run
    annotation = Annotation(
        project_id=project_id,
        trace_id=trace_id,
        annotator="system",
        comment=body.description or "",
        labels=[f"tdd_{body.type}"],
        tdd_run_id=body.tdd_run_id,
        tdd_trace_type=body.type,
    )
    db.add(annotation)

    # Update the TDD run's coded trace lists
    coded_entry = {
        "trace_id": trace_id,
        "expected_dimension": body.expected_dimension,
        "expected_score_bound": body.expected_score_bound,
        "description": body.description or "",
    }
    if body.type == "failure":
        current = list(tdd_run.coded_failure_traces or [])
        current.append(coded_entry)
        tdd_run.coded_failure_traces = current
    else:
        current = list(tdd_run.coded_passing_traces or [])
        current.append(coded_entry)
        tdd_run.coded_passing_traces = current

    await db.flush()
    return {"trace_id": trace_id, "tdd_run_id": body.tdd_run_id, "type": body.type}
