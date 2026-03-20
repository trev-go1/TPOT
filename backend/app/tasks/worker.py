"""Simple in-process background task runner.

Tracks asyncio.Tasks by ID so callers can poll status.
Suitable for single-process deployments; for production use a proper
task queue (Celery, ARQ, etc.).
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any, Coroutine

logger = logging.getLogger(__name__)

# Global registry of background tasks keyed by task_id.
background_tasks: dict[str, asyncio.Task[Any]] = {}


async def run_in_background(task_id: str, coro: Coroutine[Any, Any, Any]) -> None:
    """Wrap a coroutine in an ``asyncio.Task`` and register it.

    If a task with the same ``task_id`` already exists and is still running
    the new one is **not** started — the caller gets a warning log.

    Parameters
    ----------
    task_id:
        Unique identifier for the task (e.g. run_id or sweep_id).
    coro:
        The coroutine to execute in the background.
    """
    existing = background_tasks.get(task_id)
    if existing is not None and not existing.done():
        logger.warning("Task %s is already running — ignoring duplicate request", task_id)
        # We must close the unawaited coroutine to avoid RuntimeWarning
        coro.close()
        return

    async def _wrapper() -> None:
        try:
            await coro
            logger.info("Background task %s completed successfully", task_id)
        except Exception:
            logger.exception("Background task %s failed", task_id)

    task = asyncio.create_task(_wrapper(), name=f"tpot-bg-{task_id}")
    background_tasks[task_id] = task


def get_task_status(task_id: str) -> str:
    """Return the status of a background task.

    Returns
    -------
    str
        One of ``"running"``, ``"complete"``, ``"failed"``, or ``"not_found"``.
    """
    task = background_tasks.get(task_id)
    if task is None:
        return "not_found"
    if not task.done():
        return "running"
    exc = task.exception() if not task.cancelled() else None
    if exc is not None:
        return "failed"
    return "complete"
