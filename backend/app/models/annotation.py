"""Annotation model + AnnotationLabel junction table — human review of traces."""

from datetime import datetime
from uuid import uuid4

from sqlalchemy import DateTime, ForeignKey, Index, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Annotation(Base):
    __tablename__ = "annotations"

    annotation_id: Mapped[str] = mapped_column(
        String, primary_key=True, default=lambda: str(uuid4())
    )
    project_id: Mapped[str] = mapped_column(
        String, ForeignKey("projects.id"), nullable=False
    )
    trace_id: Mapped[str] = mapped_column(
        String, ForeignKey("traces.trace_id"), nullable=False
    )
    judge_result_id: Mapped[str | None] = mapped_column(
        String, ForeignKey("judge_results.judge_result_id"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False
    )
    updated_at: Mapped[datetime | None] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=True
    )
    annotator: Mapped[str] = mapped_column(String, nullable=False)
    comment: Mapped[str | None] = mapped_column(Text, nullable=True)
    labels: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    human_scores: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    tdd_run_id: Mapped[str | None] = mapped_column(String, nullable=True)
    tdd_trace_type: Mapped[str | None] = mapped_column(String, nullable=True)

    # Relationships
    project: Mapped["Project"] = relationship(  # noqa: F821
        "Project", back_populates="annotations"
    )
    trace: Mapped["Trace"] = relationship(  # noqa: F821
        "Trace", back_populates="annotations"
    )
    judge_result: Mapped["JudgeResult | None"] = relationship(  # noqa: F821
        "JudgeResult", back_populates="annotations"
    )
    annotation_labels: Mapped[list["AnnotationLabel"]] = relationship(
        "AnnotationLabel", back_populates="annotation", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Annotation {self.annotation_id} by={self.annotator!r}>"


class AnnotationLabel(Base):
    __tablename__ = "annotation_labels"
    __table_args__ = (
        Index("ix_annotation_labels_ann_key", "annotation_id", "label_key"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    annotation_id: Mapped[str] = mapped_column(
        String, ForeignKey("annotations.annotation_id"), nullable=False
    )
    label_key: Mapped[str] = mapped_column(String, nullable=False)

    # Relationships
    annotation: Mapped["Annotation"] = relationship(
        "Annotation", back_populates="annotation_labels"
    )

    def __repr__(self) -> str:
        return f"<AnnotationLabel {self.label_key!r}>"
