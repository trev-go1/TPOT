"""OptimizationRun model — an end-to-end prompt optimization cycle."""

from datetime import datetime
from uuid import uuid4

from sqlalchemy import DateTime, Float, Integer, JSON, String, Text, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class OptimizationRun(Base):
    __tablename__ = "optimization_runs"

    run_id: Mapped[str] = mapped_column(
        String, primary_key=True, default=lambda: str(uuid4())
    )
    project_id: Mapped[str] = mapped_column(
        String, ForeignKey("projects.id"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False
    )
    status: Mapped[str] = mapped_column(
        String,
        nullable=False,
        default="pending",
        comment="pending|analyzing|improving|replaying|comparing|complete|failed",
    )
    trigger: Mapped[str] = mapped_column(
        String, nullable=False, comment="manual|scheduled|threshold_breach"
    )
    triggered_by: Mapped[str] = mapped_column(String, nullable=False)
    filters: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    max_iterations: Mapped[int] = mapped_column(Integer, nullable=False, default=5)
    min_sample_size: Mapped[int] = mapped_column(Integer, nullable=False, default=100)
    significance_threshold: Mapped[float] = mapped_column(
        Float, nullable=False, default=0.05
    )
    improvement_plateau_threshold: Mapped[float] = mapped_column(
        Float, nullable=False, default=0.05
    )
    iterations: Mapped[list | None] = mapped_column(
        JSON, nullable=True, comment="array of iteration result objects"
    )
    final_comparison_id: Mapped[str | None] = mapped_column(String, nullable=True)
    pr_url: Mapped[str | None] = mapped_column(String, nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Relationships
    project: Mapped["Project"] = relationship(  # noqa: F821
        "Project", back_populates="optimization_runs"
    )
    traces: Mapped[list["Trace"]] = relationship(  # noqa: F821
        "Trace", back_populates="optimization_run"
    )
    prompt_drafts: Mapped[list["PromptDraft"]] = relationship(  # noqa: F821
        "PromptDraft", back_populates="optimization_run"
    )

    def __repr__(self) -> str:
        return f"<OptimizationRun {self.run_id} status={self.status!r}>"
