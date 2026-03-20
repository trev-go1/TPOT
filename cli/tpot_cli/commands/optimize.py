"""tpot optimize -- run prompt optimization.

Example usage::

    # Optimize German prompts from the last week
    tpot optimize --language de --since 2025-03-13

    # Full optimization with cost cap and auto-PR
    tpot optimize --language fr --max-iterations 5 --cost-cap 10.0 --auto-pr
"""

from __future__ import annotations

import time
from typing import Optional

import typer
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn

from tpot_cli.api_client import TpotClient
from tpot_cli.formatters.table import render_kv, render_table

app = typer.Typer(name="optimize", help="Run prompt optimization.")
console = Console()


@app.callback(invoke_without_command=True)
def optimize(
    ctx: typer.Context,
    language: Optional[str] = typer.Option(
        None, "--language", "-l", help="Target language code (e.g. de, fr)."
    ),
    content_type: Optional[str] = typer.Option(
        None, "--content-type", "-t", help="Filter by content type."
    ),
    since: Optional[str] = typer.Option(
        None, "--since", help="Start date (ISO 8601) for training data."
    ),
    until: Optional[str] = typer.Option(
        None, "--until", help="End date (ISO 8601) for training data."
    ),
    max_iterations: int = typer.Option(
        3, "--max-iterations", help="Maximum optimization iterations."
    ),
    auto_pr: bool = typer.Option(
        False, "--auto-pr", help="Automatically create a PR with the new prompt."
    ),
    cost_cap: Optional[float] = typer.Option(
        None, "--cost-cap", help="Maximum cost (USD) for the optimization run."
    ),
) -> None:
    """Create and monitor a prompt optimization run."""
    client: TpotClient = ctx.obj["client"]
    project: str = ctx.obj["project"]

    console.print("[bold]Starting optimization run...[/bold]")
    run = client.create_optimization_run(
        project,
        language=language,
        content_type=content_type,
        since=since,
        until=until,
        max_iterations=max_iterations,
        auto_pr=auto_pr,
        cost_cap=cost_cap,
    )
    run_id = run.get("id", run.get("run_id", "unknown"))
    console.print(f"Optimization run [cyan]{run_id}[/cyan] created.")

    # Poll until complete
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        task = progress.add_task("Optimizing...", total=None)
        while True:
            result = client.get_optimization_run(project, run_id)
            status = result.get("status", "unknown")
            iteration = result.get("current_iteration", "?")
            progress.update(
                task,
                description=f"Optimizing... iteration {iteration} — {status}",
            )
            if status in ("completed", "succeeded", "failed"):
                break
            time.sleep(5)

    if status == "failed":
        console.print("[red]Optimization run failed.[/red]")
        if "error" in result:
            console.print(f"[red]{result['error']}[/red]")
        raise typer.Exit(1)

    # Display results
    console.print()
    summary = result.get("summary", {})
    if summary:
        render_kv("Optimization Summary", summary)

    comparison = result.get("comparison", [])
    if comparison:
        render_table(
            title="Before vs After",
            columns=[
                {"key": "dimension", "header": "Dimension", "style": "cyan"},
                {"key": "before", "header": "Before", "justify": "right"},
                {"key": "after", "header": "After", "justify": "right"},
                {"key": "delta", "header": "Delta", "justify": "right"},
            ],
            rows=comparison,
        )

    if auto_pr and result.get("pr_url"):
        console.print(
            f"\n[green]PR created:[/green] {result['pr_url']}"
        )
