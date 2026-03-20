"""Trace model — unified record for production, sandbox, and sweep traces."""

from datetime import datetime

from sqlalchemy import (
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Trace(Base):
    __tablename__ = "traces"
    __table_args__ = (
        Index("ix_traces_project_timestamp", "project_id", "timestamp"),
        Index(
            "ix_traces_project_lang_content",
            "project_id",
            "target_language",
            "content_type",
        ),
        Index("ix_traces_project_source", "project_id", "source"),
    )

    trace_id: Mapped[str] = mapped_column(String, primary_key=True)
    project_id: Mapped[str] = mapped_column(
        String, ForeignKey("projects.id"), nullable=False
    )
    timestamp: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    request_id: Mapped[str | None] = mapped_column(String, nullable=True)
    source: Mapped[str] = mapped_column(
        String, nullable=False, comment="production|sandbox|sweep"
    )
    source_text: Mapped[str] = mapped_column(Text, nullable=False)
    source_language: Mapped[str] = mapped_column(String, nullable=False)
    target_language: Mapped[str] = mapped_column(String, nullable=False)
    content_type: Mapped[str] = mapped_column(
        String, nullable=False, comment="text|vtt|json_ui|po|xliff"
    )
    system_prompt_version: Mapped[str | None] = mapped_column(String, nullable=True)
    user_prompt_version: Mapped[str | None] = mapped_column(String, nullable=True)
    system_prompt_hash: Mapped[str | None] = mapped_column(String, nullable=True)
    user_prompt_hash: Mapped[str | None] = mapped_column(String, nullable=True)
    model_id: Mapped[str | None] = mapped_column(String, nullable=True)
    model_parameters: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    translated_text: Mapped[str] = mapped_column(Text, nullable=False)
    content_provider: Mapped[str | None] = mapped_column(String, nullable=True)
    lo_id: Mapped[str | None] = mapped_column(String, nullable=True)
    input_token_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    output_token_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    latency_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    cost_usd: Mapped[float | None] = mapped_column(Float, nullable=True)
    prompt_modules: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    optimization_run_id: Mapped[str | None] = mapped_column(
        String, ForeignKey("optimization_runs.run_id"), nullable=True
    )
    draft_id: Mapped[str | None] = mapped_column(String, nullable=True)

    # Relationships
    project: Mapped["Project"] = relationship(  # noqa: F821
        "Project", back_populates="traces"
    )
    judge_result: Mapped["JudgeResult | None"] = relationship(  # noqa: F821
        "JudgeResult", back_populates="trace", uselist=False
    )
    annotations: Mapped[list["Annotation"]] = relationship(  # noqa: F821
        "Annotation", back_populates="trace"
    )
    optimization_run: Mapped["OptimizationRun | None"] = relationship(  # noqa: F821
        "OptimizationRun", back_populates="traces"
    )

    def __repr__(self) -> str:
        return f"<Trace {self.trace_id} source={self.source!r}>"
