"""tpot judge -- batch-evaluate traces with the LLM judge.

Example usage::

    # Judge all German traces from the last 7 days
    tpot judge --since 2025-03-13 --language de

    # Judge a 10% sample of video content
    tpot judge --content-type video --sample-rate 0.1
"""

from __future__ import annotations

import time
from typing import Optional

import typer
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn

from tpot_cli.api_client import TpotClient
from tpot_cli.formatters.table import render_kv, render_table

app = typer.Typer(name="judge", help="Batch-evaluate traces with the LLM judge.")
console = Console()


@app.callback(invoke_without_command=True)
def judge(
    ctx: typer.Context,
    since: Optional[str] = typer.Option(
        None, "--since", help="Start date (ISO 8601) for trace selection."
    ),
    until: Optional[str] = typer.Option(
        None, "--until", help="End date (ISO 8601) for trace selection."
    ),
    sample_rate: float = typer.Option(
        1.0,
        "--sample-rate",
        help="Fraction of matching traces to judge (0.0-1.0).",
        min=0.0,
        max=1.0,
    ),
    language: Optional[str] = typer.Option(
        None, "--language", "-l", help="Filter traces by language code (e.g. de, fr)."
    ),
    content_type: Optional[str] = typer.Option(
        None, "--content-type", "-t", help="Filter traces by content type."
    ),
) -> None:
    """Fetch traces matching filters and submit them for judge evaluation."""
    client: TpotClient = ctx.obj["client"]
    project: str = ctx.obj["project"]

    # 1. Fetch matching traces
    console.print("[bold]Fetching traces...[/bold]")
    traces = client.list_traces(
        project,
        since=since,
        until=until,
        sample_rate=sample_rate,
        language=language,
        content_type=content_type,
    )
    if not traces:
        console.print("[yellow]No traces matched the given filters.[/yellow]")
        raise typer.Exit(0)

    trace_ids = [t["id"] for t in traces]
    console.print(f"Found [cyan]{len(trace_ids)}[/cyan] traces to evaluate.")

    # 2. Submit batch
    batch = client.create_judge_batch(project, trace_ids)
    batch_id = batch.get("id", batch.get("batch_id", "unknown"))
    console.print(f"Submitted judge batch [cyan]{batch_id}[/cyan].")

    # 3. Poll until complete
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        task = progress.add_task("Waiting for judge results...", total=None)
        while True:
            result = client.get_judge_results(project, batch_id=batch_id)
            status = result.get("status", "unknown")
            if status in ("completed", "succeeded", "failed"):
                progress.update(task, description=f"Judge batch {status}.")
                break
            time.sleep(3)

    if status == "failed":
        console.print("[red]Judge batch failed.[/red]")
        if "error" in result:
            console.print(f"[red]{result['error']}[/red]")
        raise typer.Exit(1)

    # 4. Display summary
    summary = result.get("summary", {})
    if summary:
        render_kv("Judge Summary", summary)

    scores = result.get("scores", [])
    if scores:
        render_table(
            title="Dimension Scores",
            columns=[
                {"key": "dimension", "header": "Dimension", "style": "cyan"},
                {"key": "mean", "header": "Mean", "justify": "right"},
                {"key": "p50", "header": "P50", "justify": "right"},
                {"key": "p5", "header": "P5", "justify": "right"},
                {"key": "count", "header": "Count", "justify": "right"},
            ],
            rows=scores,
        )
