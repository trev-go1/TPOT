"""Project CRUD routes."""

import re
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.project import Project
from app.schemas.project import (
    ProjectCreate,
    ProjectListResponse,
    ProjectResponse,
    ProjectUpdate,
)

router = APIRouter()


@router.post("/projects", response_model=ProjectResponse, status_code=201)
async def create_project(
    body: ProjectCreate,
    db: AsyncSession = Depends(get_db),
):
    """Create a new project. Auto-generates a slug from name if not provided."""
    slug = body.slug
    if slug is None:
        slug = re.sub(r"[^a-z0-9]+", "-", body.name.lower().strip()).strip("-")

    # Check for slug collision
    existing = await db.execute(select(Project).where(Project.slug == slug))
    if existing.scalar_one_or_none() is not None:
        raise HTTPException(status_code=409, detail=f"Slug '{slug}' already exists")

    project = Project(
        id=str(uuid4()),
        name=body.name,
        slug=slug,
        description=body.description,
        environment=body.environment,
        system_config=body.system.model_dump() if body.system else None,
        config=body.config.model_dump() if body.config else None,
    )
    db.add(project)
    await db.flush()
    return project


@router.get("/projects", response_model=ProjectListResponse)
async def list_projects(db: AsyncSession = Depends(get_db)):
    """List all projects."""
    result = await db.execute(select(Project).order_by(Project.created_at.desc()))
    projects = result.scalars().all()
    return ProjectListResponse(projects=[ProjectResponse.model_validate(p) for p in projects])


@router.get("/projects/{project_id}", response_model=ProjectResponse)
async def get_project(
    project_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Get a single project by ID."""
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if project is None:
        raise HTTPException(status_code=404, detail=f"Project {project_id} not found")
    return project


@router.patch("/projects/{project_id}", response_model=ProjectResponse)
async def update_project(
    project_id: str,
    body: ProjectUpdate,
    db: AsyncSession = Depends(get_db),
):
    """Update project configuration and metadata."""
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if project is None:
        raise HTTPException(status_code=404, detail=f"Project {project_id} not found")

    update_data = body.model_dump(exclude_unset=True)
    # Handle nested objects — convert Pydantic models to dicts for JSON columns
    if "system" in update_data and update_data["system"] is not None:
        update_data["system_config"] = update_data.pop("system")
        if hasattr(update_data["system_config"], "model_dump"):
            update_data["system_config"] = update_data["system_config"].model_dump()
    else:
        update_data.pop("system", None)

    if "config" in update_data and update_data["config"] is not None:
        config_val = update_data.pop("config")
        if hasattr(config_val, "model_dump"):
            update_data["config"] = config_val.model_dump()
        else:
            update_data["config"] = config_val

    for field, value in update_data.items():
        setattr(project, field, value)

    await db.flush()
    return project
