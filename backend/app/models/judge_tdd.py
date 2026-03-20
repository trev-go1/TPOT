"""JudgeTDDRun model — test-driven development cycle for the quality judge."""

from datetime import datetime
from uuid import uuid4

from sqlalchemy import DateTime, Float, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class JudgeTDDRun(Base):
    __tablename__ = "judge_tdd_runs"

    tdd_run_id: Mapped[str] = mapped_column(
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
        default="coding_traces",
        comment="coding_traces|iterating_judge|validating|complete|failed",
    )
    triggered_by: Mapped[str] = mapped_column(String, nullable=False)
    bug_description: Mapped[str] = mapped_column(Text, nullable=False)
    bug_category: Mapped[str] = mapped_column(String, nullable=False)
    coded_failure_traces: Mapped[list] = mapped_column(
        JSON, nullable=False, default=list
    )
    coded_passing_traces: Mapped[list] = mapped_column(
        JSON, nullable=False, default=list
    )
    iterations: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    max_iterations: Mapped[int] = mapped_column(Integer, nullable=False, default=5)
    final_judge_version: Mapped[str | None] = mapped_column(String, nullable=True)
    final_detection_rate: Mapped[float | None] = mapped_column(Float, nullable=True)
    final_false_positive_rate: Mapped[float | None] = mapped_column(
        Float, nullable=True
    )
    pr_url: Mapped[str | None] = mapped_column(String, nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Relationships
    project: Mapped["Project"] = relationship(  # noqa: F821
        "Project", back_populates="judge_tdd_runs"
    )

    def __repr__(self) -> str:
        return f"<JudgeTDDRun {self.tdd_run_id} status={self.status!r}>"
