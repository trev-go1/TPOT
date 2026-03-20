"""Project model — top-level configuration container for a translation system."""

from datetime import datetime
from uuid import uuid4

from sqlalchemy import JSON, DateTime, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Project(Base):
    __tablename__ = "projects"

    id: Mapped[str] = mapped_column(
        String, primary_key=True, default=lambda: str(uuid4())
    )
    name: Mapped[str] = mapped_column(String, nullable=False)
    slug: Mapped[str] = mapped_column(String, unique=True, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    environment: Mapped[str | None] = mapped_column(
        String, nullable=True, comment="production|qa|development|sandbox"
    )
    system_config: Mapped[dict | None] = mapped_column(
        JSON, nullable=True, comment="name, repo_url, operation_type"
    )
    config: Mapped[dict | None] = mapped_column(
        JSON,
        nullable=True,
        comment=(
            "judge_prompt_path, judge_model_id, dimensions, score_range, "
            "quality_floor, grouping_dimensions, annotation_categories, "
            "model_pricing, target_repo, prompt_directory"
        ),
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False
    )
    updated_at: Mapped[datetime | None] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=True
    )

    # Relationships
    traces: Mapped[list["Trace"]] = relationship(  # noqa: F821
        "Trace", back_populates="project", cascade="all, delete-orphan"
    )
    judge_results: Mapped[list["JudgeResult"]] = relationship(  # noqa: F821
        "JudgeResult", back_populates="project"
    )
    annotations: Mapped[list["Annotation"]] = relationship(  # noqa: F821
        "Annotation", back_populates="project"
    )
    issue_reports: Mapped[list["IssueReport"]] = relationship(  # noqa: F821
        "IssueReport", back_populates="project"
    )
    optimization_runs: Mapped[list["OptimizationRun"]] = relationship(  # noqa: F821
        "OptimizationRun", back_populates="project"
    )
    model_sweeps: Mapped[list["ModelSweep"]] = relationship(  # noqa: F821
        "ModelSweep", back_populates="project"
    )
    judge_tdd_runs: Mapped[list["JudgeTDDRun"]] = relationship(  # noqa: F821
        "JudgeTDDRun", back_populates="project"
    )

    def __repr__(self) -> str:
        return f"<Project slug={self.slug!r}>"
