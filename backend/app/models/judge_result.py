"""JudgeResult model — automated quality assessment of a single trace."""

from datetime import datetime
from uuid import uuid4

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, JSON, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class JudgeResult(Base):
    __tablename__ = "judge_results"

    judge_result_id: Mapped[str] = mapped_column(
        String, primary_key=True, default=lambda: str(uuid4())
    )
    trace_id: Mapped[str] = mapped_column(
        String, ForeignKey("traces.trace_id"), unique=True, nullable=False
    )
    project_id: Mapped[str] = mapped_column(
        String, ForeignKey("projects.id"), nullable=False
    )
    timestamp: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    assessment_prompt_version: Mapped[str] = mapped_column(String, nullable=False)
    assessment_prompt_hash: Mapped[str | None] = mapped_column(String, nullable=True)
    judge_model_id: Mapped[str] = mapped_column(String, nullable=False)
    judge_input_token_count: Mapped[int | None] = mapped_column(
        Integer, nullable=True
    )
    judge_output_token_count: Mapped[int | None] = mapped_column(
        Integer, nullable=True
    )
    judge_latency_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    judge_cost_usd: Mapped[float | None] = mapped_column(Float, nullable=True)
    scores: Mapped[dict] = mapped_column(
        JSON, nullable=False, comment="dimension -> {score, label, why}"
    )
    overall_numeric_score: Mapped[float] = mapped_column(Float, nullable=False)
    pass_: Mapped[bool] = mapped_column(
        "pass", Boolean, nullable=False
    )
    failing_dimensions: Mapped[list] = mapped_column(JSON, nullable=False)
    # Denormalized fields for efficient querying
    source_language: Mapped[str] = mapped_column(String, nullable=False)
    target_language: Mapped[str] = mapped_column(String, nullable=False)
    content_type: Mapped[str] = mapped_column(String, nullable=False)
    system_prompt_version: Mapped[str | None] = mapped_column(String, nullable=True)
    user_prompt_version: Mapped[str | None] = mapped_column(String, nullable=True)

    # Relationships
    trace: Mapped["Trace"] = relationship(  # noqa: F821
        "Trace", back_populates="judge_result"
    )
    project: Mapped["Project"] = relationship(  # noqa: F821
        "Project", back_populates="judge_results"
    )
    annotations: Mapped[list["Annotation"]] = relationship(  # noqa: F821
        "Annotation", back_populates="judge_result"
    )

    def __repr__(self) -> str:
        return (
            f"<JudgeResult {self.judge_result_id} "
            f"score={self.overall_numeric_score} pass={self.pass_}>"
        )
