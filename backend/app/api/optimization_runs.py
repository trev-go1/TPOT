"""Optimization run lifecycle routes."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_project
from app.database import get_db
from app.models.optimization_run import OptimizationRun
from app.models.project import Project
from app.schemas.optimization_run import (
    OptimizationRunCreate,
    OptimizationRunListResponse,
    OptimizationRunResponse,
)

router = APIRouter()


@router.post(
    "/projects/{project_id}/optimization-runs",
    response_model=OptimizationRunResponse,
    status_code=202,
)
async def create_optimization_run(
    project_id: str,
    body: OptimizationRunCreate,
    db: AsyncSession = Depends(get_db),
    project: Project = Depends(get_project),
):
    """Create an optimization run. Returns 202 with run_id and status_url.

    Actual optimization execution is handled asynchronously by the service layer.
    """
    run = OptimizationRun(
        project_id=project_id,
        status="pending",
        trigger="manual",
        triggered_by="system",
        filters=body.filters.model_dump() if body.filters else None,
        max_iterations=body.max_iterations,
    )
    db.add(run)
    await db.flush()
    return run


@router.get(
    "/projects/{project_id}/optimization-runs",
    response_model=OptimizationRunListResponse,
)
async def list_optimization_runs(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    project: Project = Depends(get_project),
):
    """List all optimization runs for a project."""
    result = await db.execute(
        select(OptimizationRun)
        .where(OptimizationRun.project_id == project_id)
        .order_by(OptimizationRun.created_at.desc())
    )
    runs = result.scalars().all()

    count = len(runs)
    return OptimizationRunListResponse(
        total=count,
        runs=[OptimizationRunResponse.model_validate(r) for r in runs],
    )


@router.get(
    "/projects/{project_id}/optimization-runs/{run_id}",
    response_model=OptimizationRunResponse,
)
async def get_optimization_run(
    project_id: str,
    run_id: str,
    db: AsyncSession = Depends(get_db),
    project: Project = Depends(get_project),
):
    """Get optimization run detail."""
    result = await db.execute(
        select(OptimizationRun).where(
            OptimizationRun.run_id == run_id,
            OptimizationRun.project_id == project_id,
        )
    )
    run = result.scalar_one_or_none()
    if run is None:
        raise HTTPException(
            status_code=404, detail=f"OptimizationRun {run_id} not found"
        )
    return run


@router.post(
    "/projects/{project_id}/optimization-runs/{run_id}/approve",
)
async def approve_optimization_run(
    project_id: str,
    run_id: str,
    db: AsyncSession = Depends(get_db),
    project: Project = Depends(get_project),
):
    """Approve an optimization run (mark as approved)."""
    result = await db.execute(
        select(OptimizationRun).where(
            OptimizationRun.run_id == run_id,
            OptimizationRun.project_id == project_id,
        )
    )
    run = result.scalar_one_or_none()
    if run is None:
        raise HTTPException(
            status_code=404, detail=f"OptimizationRun {run_id} not found"
        )

    run.status = "approved"
    await db.flush()
    return {"run_id": run.run_id, "status": run.status}


@router.post(
    "/projects/{project_id}/optimization-runs/{run_id}/reject",
)
async def reject_optimization_run(
    project_id: str,
    run_id: str,
    db: AsyncSession = Depends(get_db),
    project: Project = Depends(get_project),
):
    """Reject an optimization run."""
    result = await db.execute(
        select(OptimizationRun).where(
            OptimizationRun.run_id == run_id,
            OptimizationRun.project_id == project_id,
        )
    )
    run = result.scalar_one_or_none()
    if run is None:
        raise HTTPException(
            status_code=404, detail=f"OptimizationRun {run_id} not found"
        )

    run.status = "rejected"
    await db.flush()
    return {"run_id": run.run_id, "status": run.status}
