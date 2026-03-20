"""Prompt draft listing and detail routes."""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_project
from app.database import get_db
from app.models.optimization_run import OptimizationRun
from app.models.project import Project
from app.models.prompt_draft import PromptDraft
from app.schemas.prompt import PromptDraftListResponse, PromptDraftResponse

router = APIRouter()


@router.get(
    "/projects/{project_id}/prompts",
    response_model=PromptDraftListResponse,
)
async def list_prompt_drafts(
    project_id: str,
    prompt_type: str | None = Query(None, description="Filter by prompt_type"),
    content_type: str | None = Query(None, description="Filter by content_type"),
    db: AsyncSession = Depends(get_db),
    project: Project = Depends(get_project),
):
    """List prompt draft versions for a project.

    Queries PromptDraft via OptimizationRun (which belongs to the project).
    """
    # Get all optimization run IDs for this project
    run_ids_query = select(OptimizationRun.run_id).where(
        OptimizationRun.project_id == project_id
    )

    query = select(PromptDraft).where(
        PromptDraft.optimization_run_id.in_(run_ids_query)
    )

    if prompt_type is not None:
        query = query.where(PromptDraft.prompt_type == prompt_type)
    if content_type is not None:
        query = query.where(PromptDraft.content_type == content_type)

    query = query.order_by(PromptDraft.created_at.desc())
    result = await db.execute(query)
    drafts = result.scalars().all()

    return PromptDraftListResponse(
        drafts=[PromptDraftResponse.model_validate(d) for d in drafts]
    )


@router.get(
    "/projects/{project_id}/prompts/{draft_id}",
    response_model=PromptDraftResponse,
)
async def get_prompt_draft(
    project_id: str,
    draft_id: str,
    db: AsyncSession = Depends(get_db),
    project: Project = Depends(get_project),
):
    """Get a single prompt draft with its content."""
    # Verify the draft belongs to an optimization run for this project
    run_ids_query = select(OptimizationRun.run_id).where(
        OptimizationRun.project_id == project_id
    )

    result = await db.execute(
        select(PromptDraft).where(
            PromptDraft.draft_id == draft_id,
            PromptDraft.optimization_run_id.in_(run_ids_query),
        )
    )
    draft = result.scalar_one_or_none()
    if draft is None:
        raise HTTPException(
            status_code=404, detail=f"PromptDraft {draft_id} not found"
        )
    return draft
