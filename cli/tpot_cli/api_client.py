"""Synchronous HTTP client for the TPOT backend API."""

from __future__ import annotations

from typing import Any

import httpx

from tpot_cli.config import TpotConfig


class TpotClient:
    """Thin wrapper around httpx for talking to the TPOT API.

    All methods are synchronous — the CLI does not need async IO.
    """

    def __init__(self, config: TpotConfig) -> None:
        self.config = config
        self._client = httpx.Client(
            base_url=config.api_url.rstrip("/"),
            timeout=120.0,
            headers={"Accept": "application/json"},
        )

    def close(self) -> None:
        self._client.close()

    # ------------------------------------------------------------------
    # Projects
    # ------------------------------------------------------------------

    def list_projects(self) -> list[dict[str, Any]]:
        """List all projects."""
        resp = self._client.get("/api/v1/projects")
        resp.raise_for_status()
        return resp.json()

    def get_project(self, project_id: str) -> dict[str, Any]:
        """Get a single project by ID or slug."""
        resp = self._client.get(f"/api/v1/projects/{project_id}")
        resp.raise_for_status()
        return resp.json()

    # ------------------------------------------------------------------
    # Traces
    # ------------------------------------------------------------------

    def list_traces(
        self, project_id: str, **filters: Any
    ) -> list[dict[str, Any]]:
        """List traces for a project, with optional filters."""
        resp = self._client.get(
            f"/api/v1/projects/{project_id}/traces",
            params={k: v for k, v in filters.items() if v is not None},
        )
        resp.raise_for_status()
        return resp.json()

    def get_trace(self, project_id: str, trace_id: str) -> dict[str, Any]:
        """Get a single trace."""
        resp = self._client.get(
            f"/api/v1/projects/{project_id}/traces/{trace_id}"
        )
        resp.raise_for_status()
        return resp.json()

    # ------------------------------------------------------------------
    # Judge
    # ------------------------------------------------------------------

    def create_judge_batch(
        self,
        project_id: str,
        trace_ids: list[str],
        prompt_version: str | None = None,
    ) -> dict[str, Any]:
        """Submit a batch of traces for judge evaluation."""
        payload: dict[str, Any] = {"trace_ids": trace_ids}
        if prompt_version is not None:
            payload["prompt_version"] = prompt_version
        resp = self._client.post(
            f"/api/v1/projects/{project_id}/judge/batch",
            json=payload,
        )
        resp.raise_for_status()
        return resp.json()

    def get_judge_results(
        self, project_id: str, **filters: Any
    ) -> dict[str, Any]:
        """Retrieve judge evaluation results."""
        resp = self._client.get(
            f"/api/v1/projects/{project_id}/judge/results",
            params={k: v for k, v in filters.items() if v is not None},
        )
        resp.raise_for_status()
        return resp.json()

    # ------------------------------------------------------------------
    # Metrics
    # ------------------------------------------------------------------

    def get_metrics(self, project_id: str, **params: Any) -> dict[str, Any]:
        """Get quality / performance metrics for a project."""
        resp = self._client.get(
            f"/api/v1/projects/{project_id}/metrics",
            params={k: v for k, v in params.items() if v is not None},
        )
        resp.raise_for_status()
        return resp.json()

    # ------------------------------------------------------------------
    # Optimization
    # ------------------------------------------------------------------

    def create_optimization_run(
        self, project_id: str, **params: Any
    ) -> dict[str, Any]:
        """Start a new prompt optimization run."""
        resp = self._client.post(
            f"/api/v1/projects/{project_id}/optimize",
            json={k: v for k, v in params.items() if v is not None},
        )
        resp.raise_for_status()
        return resp.json()

    def get_optimization_run(
        self, project_id: str, run_id: str
    ) -> dict[str, Any]:
        """Poll the status of an optimization run."""
        resp = self._client.get(
            f"/api/v1/projects/{project_id}/optimize/{run_id}"
        )
        resp.raise_for_status()
        return resp.json()

    # ------------------------------------------------------------------
    # Model Sweep
    # ------------------------------------------------------------------

    def create_model_sweep(
        self, project_id: str, **params: Any
    ) -> dict[str, Any]:
        """Start a model sweep (compare multiple models)."""
        resp = self._client.post(
            f"/api/v1/projects/{project_id}/sweep",
            json={k: v for k, v in params.items() if v is not None},
        )
        resp.raise_for_status()
        return resp.json()

    def get_model_sweep(
        self, project_id: str, sweep_id: str
    ) -> dict[str, Any]:
        """Poll the status of a model sweep."""
        resp = self._client.get(
            f"/api/v1/projects/{project_id}/sweep/{sweep_id}"
        )
        resp.raise_for_status()
        return resp.json()

    # ------------------------------------------------------------------
    # Judge TDD
    # ------------------------------------------------------------------

    def create_judge_tdd(
        self, project_id: str, **params: Any
    ) -> dict[str, Any]:
        """Start a judge TDD (test-driven development) run."""
        resp = self._client.post(
            f"/api/v1/projects/{project_id}/judge-tdd",
            json={k: v for k, v in params.items() if v is not None},
        )
        resp.raise_for_status()
        return resp.json()

    def get_judge_tdd(
        self, project_id: str, tdd_run_id: str
    ) -> dict[str, Any]:
        """Poll the status of a judge TDD run."""
        resp = self._client.get(
            f"/api/v1/projects/{project_id}/judge-tdd/{tdd_run_id}"
        )
        resp.raise_for_status()
        return resp.json()

    # ------------------------------------------------------------------
    # Code a Trace (label / annotate)
    # ------------------------------------------------------------------

    def code_trace(
        self, project_id: str, trace_id: str, **params: Any
    ) -> dict[str, Any]:
        """Code (annotate) a trace with labels."""
        resp = self._client.post(
            f"/api/v1/projects/{project_id}/traces/{trace_id}/code",
            json={k: v for k, v in params.items() if v is not None},
        )
        resp.raise_for_status()
        return resp.json()

    # ------------------------------------------------------------------
    # Costs
    # ------------------------------------------------------------------

    def get_cost_metrics(
        self, project_id: str, **params: Any
    ) -> dict[str, Any]:
        """Retrieve cost metrics for a project."""
        resp = self._client.get(
            f"/api/v1/projects/{project_id}/costs",
            params={k: v for k, v in params.items() if v is not None},
        )
        resp.raise_for_status()
        return resp.json()
