"""IssueReport model — aggregated quality issues over a date range."""

from datetime import datetime
from uuid import uuid4

from sqlalchemy import DateTime, ForeignKey, Integer, JSON, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class IssueReport(Base):
    __tablename__ = "issue_reports"

    issue_report_id: Mapped[str] = mapped_column(
        String, primary_key=True, default=lambda: str(uuid4())
    )
    project_id: Mapped[str] = mapped_column(
        String, ForeignKey("projects.id"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False
    )
    trace_date_range: Mapped[dict] = mapped_column(
        JSON, nullable=False, comment="{from, to}"
    )
    total_traces_analyzed: Mapped[int] = mapped_column(Integer, nullable=False)
    issues: Mapped[list] = mapped_column(
        JSON, nullable=False, comment="array of issue objects"
    )

    # Relationships
    project: Mapped["Project"] = relationship(  # noqa: F821
        "Project", back_populates="issue_reports"
    )
    prompt_drafts: Mapped[list["PromptDraft"]] = relationship(  # noqa: F821
        "PromptDraft", back_populates="issue_report"
    )

    def __repr__(self) -> str:
        return (
            f"<IssueReport {self.issue_report_id} "
            f"traces={self.total_traces_analyzed}>"
        )
