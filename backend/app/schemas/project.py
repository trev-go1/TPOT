"""Pydantic schemas for Project CRUD operations."""

from __future__ import annotations

import re
from datetime import datetime

from pydantic import BaseModel, ConfigDict, model_validator


# --- Nested value objects ---


class SystemConfig(BaseModel):
    """Describes the upstream system this project traces."""

    name: str
    repo_url: str | None = None
    operation_type: str  # translation|classification|generation|extraction|custom


class ScoreRange(BaseModel):
    """Allowed score values for judge dimensions."""

    min: int = 1
    max: int = 5
    na_allowed: bool = True


class AnnotationCategory(BaseModel):
    """A single category in the axial-coding taxonomy."""

    key: str
    label: str
    color: str


class ModelPricing(BaseModel):
    """Per-model token pricing used for cost calculations."""

    input_per_1k: float
    output_per_1k: float


class ProjectConfig(BaseModel):
    """Project-level configuration (judge, dimensions, pricing, etc.)."""

    judge_prompt_path: str | None = None
    judge_model_id: str | None = None
    dimensions: list[str] = []
    score_range: ScoreRange = ScoreRange()
    quality_floor: float = 3.5
    grouping_dimensions: list[str] = []
    annotation_categories: list[AnnotationCategory] = []
    model_pricing: dict[str, ModelPricing] = {}
    target_repo: str | None = None
    prompt_directory: str | None = None


# --- Request schemas ---


class ProjectCreate(BaseModel):
    """Payload for POST /api/v1/projects."""

    name: str
    slug: str | None = None
    description: str | None = None
    environment: str | None = None
    system: SystemConfig
    config: ProjectConfig

    @model_validator(mode="after")
    def _auto_slug(self) -> ProjectCreate:
        """Generate a URL-safe slug from the name when not provided."""
        if self.slug is None:
            slug = self.name.lower().strip()
            slug = re.sub(r"[^a-z0-9]+", "-", slug).strip("-")
            self.slug = slug
        return self


class ProjectUpdate(BaseModel):
    """Payload for PATCH /api/v1/projects/{project_id}.  All fields optional."""

    name: str | None = None
    slug: str | None = None
    description: str | None = None
    environment: str | None = None
    system: SystemConfig | None = None
    config: ProjectConfig | None = None


# --- Response schemas ---


class ProjectResponse(BaseModel):
    """Single project returned from the API."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    slug: str
    description: str | None = None
    environment: str | None = None
    system_config: SystemConfig | None = None
    config: ProjectConfig | None = None
    created_at: datetime
    updated_at: datetime | None = None


class ProjectListResponse(BaseModel):
    """Wrapper for GET /api/v1/projects."""

    projects: list[ProjectResponse]
