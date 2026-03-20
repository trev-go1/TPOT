"""Simple in-process background task registry."""

from app.tasks.worker import background_tasks, get_task_status, run_in_background

__all__ = ["background_tasks", "get_task_status", "run_in_background"]
