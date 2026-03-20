"""PromptDraft model — a candidate prompt revision produced during optimization."""

from datetime import datetime
from uuid import uuid4

from sqlalchemy import DateTime, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class PromptDraft(Base):
    __tablename__ = "prompt_drafts"

    draft_id: Mapped[str] = mapped_column(
        String, primary_key=True, default=lambda: str(uuid4())
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False
    )
    iteration: Mapped[int] = mapped_column(Integer, nullable=False)
    optimization_run_id: Mapped[str] = mapped_column(
        String, ForeignKey("optimization_runs.run_id"), nullable=False
    )
    issue_report_id: Mapped[str | None] = mapped_column(
        String, ForeignKey("issue_reports.issue_report_id"), nullable=True
    )
    prompt_type: Mapped[str] = mapped_column(
        String,
        nullable=False,
        comment="system_prompt|user_prompt|glossary|language_rules",
    )
    content_type: Mapped[str] = mapped_column(String, nullable=False)
    base_version: Mapped[str] = mapped_column(String, nullable=False)
    draft_content: Mapped[str] = mapped_column(Text, nullable=False)
    changes_made: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    rationale: Mapped[str] = mapped_column(Text, nullable=False)

    # Relationships
    optimization_run: Mapped["OptimizationRun"] = relationship(  # noqa: F821
        "OptimizationRun", back_populates="prompt_drafts"
    )
    issue_report: Mapped["IssueReport | None"] = relationship(  # noqa: F821
        "IssueReport", back_populates="prompt_drafts"
    )

    def __repr__(self) -> str:
        return (
            f"<PromptDraft {self.draft_id} "
            f"type={self.prompt_type!r} iter={self.iteration}>"
        )
