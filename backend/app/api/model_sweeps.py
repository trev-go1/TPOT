"""Model sweep routes."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_project
from app.database import get_db
from app.models.model_sweep import ModelSweep
from app.models.project import Project
from app.schemas.model_sweep import ModelSweepCreate, ModelSweepResponse

router = APIRouter()


@router.post(
    "/projects/{project_id}/model-sweeps",
    response_model=ModelSweepResponse,
    status_code=202,
)
async def create_model_sweep(
    project_id: str,
    body: ModelSweepCreate,
    db: AsyncSession = Depends(get_db),
    project: Project = Depends(get_project),
):
    """Create a model sweep. Returns 202 — actual execution is async."""
    sweep = ModelSweep(
        project_id=project_id,
        status="pending",
        sample_size=body.sample_size,
        content_types=body.filters.get("content_types", []) if body.filters else [],
        languages=body.filters.get("languages", []) if body.filters else [],
        baseline_model_id=body.models[0] if body.models else "",
        models=[{"model_id": m, "status": "pending"} for m in body.models],
    )
    db.add(sweep)
    await db.flush()
    return sweep


@router.get(
    "/projects/{project_id}/model-sweeps/{sweep_id}",
    response_model=ModelSweepResponse,
)
async def get_model_sweep(
    project_id: str,
    sweep_id: str,
    db: AsyncSession = Depends(get_db),
    project: Project = Depends(get_project),
):
    """Get model sweep results."""
    result = await db.execute(
        select(ModelSweep).where(
            ModelSweep.sweep_id == sweep_id,
            ModelSweep.project_id == project_id,
        )
    )
    sweep = result.scalar_one_or_none()
    if sweep is None:
        raise HTTPException(
            status_code=404, detail=f"ModelSweep {sweep_id} not found"
        )
    return sweep
