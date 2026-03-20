"""tpot sweep -- compare multiple models on the same traces.

Example usage::

    # Sweep three models on German video content
    tpot sweep --models gpt-4o,claude-3-haiku,gemini-1.5-flash \\
               --language de --content-type video --sample-size 100

    # Sweep with a quality floor
    tpot sweep --models gpt-4o-mini,claude-3-haiku --quality-floor 0.8
"""

from __future__ import annotations

import time
from typing import Optional

import typer
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn

from tpot_cli.api_client import TpotClient
from tpot_cli.formatters.table import render_table

app = typer.Typer(name="sweep", help="Compare multiple models on the same traces.")
console = Console()


@app.callback(invoke_without_command=True)
def sweep(
    ctx: typer.Context,
    models: str = typer.Option(
        ...,
        "--models",
        "-m",
        help="Comma-separated list of model names to compare.",
    ),
    judge_model: Optional[str] = typer.Option(
        None, "--judge-model", help="Model to use as judge (default: project setting)."
    ),
    language: Optional[str] = typer.Option(
        None, "--language", "-l", help="Filter traces by language code."
    ),
    content_type: Optional[str] = typer.Option(
        None, "--content-type", "-t", help="Filter traces by content type."
    ),
    sample_size: int = typer.Option(
        50, "--sample-size", "-n", help="Number of traces to include in the sweep."
    ),
    quality_floor: Optional[float] = typer.Option(
        None,
        "--quality-floor",
        help="Minimum acceptable quality score (0.0-1.0).",
        min=0.0,
        max=1.0,
    ),
) -> None:
    """Start a model sweep and display ranked results."""
    client: TpotClient = ctx.obj["client"]
    project: str = ctx.obj["project"]

    model_list = [m.strip() for m in models.split(",") if m.strip()]
    if len(model_list) < 2:
        console.print("[red]Provide at least two models to compare.[/red]")
        raise typer.Exit(1)

    console.print(
        f"[bold]Starting sweep[/bold] across {len(model_list)} models "
        f"with {sample_size} traces..."
    )

    run = client.create_model_sweep(
        project,
        models=model_list,
        judge_model=judge_model,
        language=language,
        content_type=content_type,
        sample_size=sample_size,
        quality_floor=quality_floor,
    )
    sweep_id = run.get("id", run.get("sweep_id", "unknown"))
    console.print(f"Sweep [cyan]{sweep_id}[/cyan] created.")

    # Poll
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        task = progress.add_task("Running sweep...", total=None)
        while True:
            result = client.get_model_sweep(project, sweep_id)
            status = result.get("status", "unknown")
            progress.update(task, description=f"Sweep {status}...")
            if status in ("completed", "succeeded", "failed"):
                break
            time.sleep(5)

    if status == "failed":
        console.print("[red]Sweep failed.[/red]")
        if "error" in result:
            console.print(f"[red]{result['error']}[/red]")
        raise typer.Exit(1)

    # Display ranked results
    rankings = result.get("rankings", [])
    if rankings:
        render_table(
            title="Model Sweep Results (ranked)",
            columns=[
                {"key": "rank", "header": "#", "justify": "right"},
                {"key": "model", "header": "Model", "style": "cyan"},
                {"key": "mean_score", "header": "Mean Score", "justify": "right"},
                {"key": "p50_score", "header": "P50", "justify": "right"},
                {"key": "p5_score", "header": "P5", "justify": "right"},
                {"key": "cost_per_trace", "header": "Cost/Trace", "justify": "right"},
                {"key": "meets_floor", "header": "Meets Floor", "justify": "center"},
            ],
            rows=rankings,
        )
    else:
        console.print("[yellow]No ranking data returned.[/yellow]")
