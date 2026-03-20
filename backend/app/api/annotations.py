"""Annotation CRUD routes."""

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_project
from app.database import get_db
from app.models.annotation import Annotation, AnnotationLabel
from app.models.project import Project
from app.schemas.annotation import (
    AnnotationCreate,
    AnnotationListResponse,
    AnnotationResponse,
    AnnotationUpdate,
)

router = APIRouter()


@router.post(
    "/projects/{project_id}/annotations",
    response_model=AnnotationResponse,
    status_code=201,
)
async def create_annotation(
    project_id: str,
    body: AnnotationCreate,
    db: AsyncSession = Depends(get_db),
    project: Project = Depends(get_project),
):
    """Create an annotation on a trace. Annotator defaults to 'system'."""
    annotation = Annotation(
        project_id=project_id,
        trace_id=body.trace_id,
        judge_result_id=body.judge_result_id,
        annotator="system",
        comment=body.comment,
        labels=body.labels,
        human_scores=(
            {k: v.model_dump() for k, v in body.human_scores.items()}
            if body.human_scores
            else None
        ),
    )
    db.add(annotation)
    await db.flush()

    # Insert into AnnotationLabel junction table for each label
    for label_key in body.labels:
        annotation_label = AnnotationLabel(
            annotation_id=annotation.annotation_id,
            label_key=label_key,
        )
        db.add(annotation_label)

    await db.flush()
    return annotation


@router.get(
    "/projects/{project_id}/annotations",
    response_model=AnnotationListResponse,
)
async def list_annotations(
    project_id: str,
    trace_id: str | None = Query(None, description="Filter by trace_id"),
    label: str | None = Query(None, description="Filter by label"),
    annotator: str | None = Query(None, description="Filter by annotator"),
    db: AsyncSession = Depends(get_db),
    project: Project = Depends(get_project),
):
    """Query annotations with optional filters."""
    query = select(Annotation).where(Annotation.project_id == project_id)
    count_query = (
        select(func.count())
        .select_from(Annotation)
        .where(Annotation.project_id == project_id)
    )

    if trace_id is not None:
        query = query.where(Annotation.trace_id == trace_id)
        count_query = count_query.where(Annotation.trace_id == trace_id)
    if label is not None:
        # Filter annotations whose JSON labels array contains this label
        query = query.where(Annotation.labels.contains(label))
        count_query = count_query.where(Annotation.labels.contains(label))
    if annotator is not None:
        query = query.where(Annotation.annotator == annotator)
        count_query = count_query.where(Annotation.annotator == annotator)

    total_result = await db.execute(count_query)
    total = total_result.scalar()

    query = query.order_by(Annotation.created_at.desc())
    result = await db.execute(query)
    annotations = result.scalars().all()

    return AnnotationListResponse(
        total=total,
        annotations=[AnnotationResponse.model_validate(a) for a in annotations],
    )


@router.patch(
    "/projects/{project_id}/annotations/{annotation_id}",
    response_model=AnnotationResponse,
)
async def update_annotation(
    project_id: str,
    annotation_id: str,
    body: AnnotationUpdate,
    db: AsyncSession = Depends(get_db),
    project: Project = Depends(get_project),
):
    """Update labels, comment, or human_scores on an annotation."""
    result = await db.execute(
        select(Annotation).where(
            Annotation.annotation_id == annotation_id,
            Annotation.project_id == project_id,
        )
    )
    annotation = result.scalar_one_or_none()
    if annotation is None:
        raise HTTPException(
            status_code=404, detail=f"Annotation {annotation_id} not found"
        )

    update_data = body.model_dump(exclude_unset=True)

    # Handle human_scores conversion
    if "human_scores" in update_data and update_data["human_scores"] is not None:
        update_data["human_scores"] = {
            k: v.model_dump() if hasattr(v, "model_dump") else v
            for k, v in update_data["human_scores"].items()
        }

    # If labels are being updated, sync the AnnotationLabel junction table
    if "labels" in update_data and update_data["labels"] is not None:
        new_labels = update_data["labels"]

        # Delete existing AnnotationLabel rows
        existing_labels_result = await db.execute(
            select(AnnotationLabel).where(
                AnnotationLabel.annotation_id == annotation_id
            )
        )
        for existing_label in existing_labels_result.scalars().all():
            await db.delete(existing_label)

        # Insert new AnnotationLabel rows
        for label_key in new_labels:
            annotation_label = AnnotationLabel(
                annotation_id=annotation_id,
                label_key=label_key,
            )
            db.add(annotation_label)

    for field, value in update_data.items():
        setattr(annotation, field, value)

    await db.flush()
    return annotation


@router.delete(
    "/projects/{project_id}/annotations/{annotation_id}",
    status_code=204,
)
async def delete_annotation(
    project_id: str,
    annotation_id: str,
    db: AsyncSession = Depends(get_db),
    project: Project = Depends(get_project),
):
    """Delete an annotation."""
    result = await db.execute(
        select(Annotation).where(
            Annotation.annotation_id == annotation_id,
            Annotation.project_id == project_id,
        )
    )
    annotation = result.scalar_one_or_none()
    if annotation is None:
        raise HTTPException(
            status_code=404, detail=f"Annotation {annotation_id} not found"
        )

    await db.delete(annotation)
    await db.flush()
    return Response(status_code=204)
