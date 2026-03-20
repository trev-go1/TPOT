"""ModelSweep model — comparative evaluation of multiple LLMs."""

from datetime import datetime
from uuid import uuid4

from sqlalchemy import DateTime, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class ModelSweep(Base):
    __tablename__ = "model_sweeps"

    sweep_id: Mapped[str] = mapped_column(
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
        comment="pending|running|complete|failed",
    )
    sample_size: Mapped[int] = mapped_column(Integer, nullable=False)
    content_types: Mapped[list] = mapped_column(JSON, nullable=False)
    languages: Mapped[list] = mapped_column(JSON, nullable=False)
    baseline_model_id: Mapped[str] = mapped_column(String, nullable=False)
    models: Mapped[list] = mapped_column(
        JSON, nullable=False, comment="array of model result objects"
    )
    recommendation: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Relationships
    project: Mapped["Project"] = relationship(  # noqa: F821
        "Project", back_populates="model_sweeps"
    )

    def __repr__(self) -> str:
        return f"<ModelSweep {self.sweep_id} status={self.status!r}>"
