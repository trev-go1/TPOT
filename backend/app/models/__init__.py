"""TPOT ORM models — import all models so they register with Base.metadata."""

from app.models.project import Project
from app.models.trace import Trace
from app.models.judge_result import JudgeResult
from app.models.annotation import Annotation, AnnotationLabel
from app.models.issue_report import IssueReport
from app.models.prompt_draft import PromptDraft
from app.models.optimization_run import OptimizationRun
from app.models.model_sweep import ModelSweep
from app.models.judge_tdd import JudgeTDDRun

__all__ = [
    "Project",
    "Trace",
    "JudgeResult",
    "Annotation",
    "AnnotationLabel",
    "IssueReport",
    "PromptDraft",
    "OptimizationRun",
    "ModelSweep",
    "JudgeTDDRun",
]
