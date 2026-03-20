"""tpot status -- check the status of a run.

Example usage::

    # Check an optimization run
    tpot status --run-id 550e8400-e29b-41d4-a716-446655440000
"""

from __future__ import annotations

from typing import Optional

import typer
from rich.console import Console

from tpot_cli.api_client import TpotClient
from tpot_cli.formatters.table import render_kv, render_status

app = typer.Typer(name="status", help="Check the status of a run.")
console = Console()


@app.callback(invoke_without_command=True)
def status(
    ctx: typer.Context,
    run_id: str = typer.Option(
        ..., "--run-id", help="UUID of the run to query."
    ),
    run_type: Optional[str] = typer.Option(
        None,
        "--type",
        help="Run type hint: optimize, sweep, judge-tdd. Auto-detected if omitted.",
    ),
) -> None:
    """Query the status of a run and display it."""
    client: TpotClient = ctx.obj["client"]
    project: str = ctx.obj["project"]

    # Try each endpoint in priority order if type not specified
    endpoints = {
        "optimize": lambda: client.get_optimization_run(project, run_id),
        "sweep": lambda: client.get_model_sweep(project, run_id),
        "judge-tdd": lambda: client.get_judge_tdd(project, run_id),
    }

    if run_type and run_type in endpoints:
        try:
            result = endpoints[run_type]()
        except Exception as exc:
            console.print(f"[red]Failed to fetch status: {exc}[/red]")
            raise typer.Exit(1)
    else:
        # Auto-detect by trying each
        result = None
        for name, fetcher in endpoints.items():
            try:
                result = fetcher()
                run_type = name
                break
            except Exception:
                continue
        if result is None:
            console.print(
                f"[red]Could not find run {run_id}. "
                f"Try specifying --type (optimize, sweep, judge-tdd).[/red]"
            )
            raise typer.Exit(1)

    run_status = result.get("status", "unknown")
    render_status(f"{run_type} run {run_id}", run_status)

    # Show details
    detail_keys = {
        "created_at",
        "updated_at",
        "current_iteration",
        "max_iterations",
        "language",
        "content_type",
        "cost",
        "error",
    }
    details = {k: v for k, v in result.items() if k in detail_keys and v is not None}
    if details:
        render_kv("Run Details", details)
