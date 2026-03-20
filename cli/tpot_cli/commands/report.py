"""tpot report -- generate quality reports.

Example usage::

    # Markdown report to stdout
    tpot report --since 2025-03-01

    # JSON report written to file
    tpot report --since 2025-03-01 --format json --output report.json
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console

from tpot_cli.api_client import TpotClient
from tpot_cli.formatters.markdown import build_quality_report
from tpot_cli.formatters.table import render_kv, render_table

app = typer.Typer(name="report", help="Generate quality reports.")
console = Console()


@app.callback(invoke_without_command=True)
def report(
    ctx: typer.Context,
    since: Optional[str] = typer.Option(
        None, "--since", help="Start date (ISO 8601)."
    ),
    output_format: str = typer.Option(
        "markdown", "--format", help="Output format: markdown or json."
    ),
    output: Optional[Path] = typer.Option(
        None, "--output", "-o", help="Write report to this file instead of stdout."
    ),
) -> None:
    """Generate a quality report from metrics data."""
    client: TpotClient = ctx.obj["client"]
    project: str = ctx.obj["project"]

    metrics = client.get_metrics(project, since=since)

    if output_format == "json":
        text = json.dumps(metrics, indent=2, default=str)
    else:
        text = build_quality_report(
            project=project,
            period=f"{since or 'all time'} to now",
            summary=metrics.get("summary", {}),
            dimension_scores=metrics.get("dimension_scores", []),
            language_breakdown=metrics.get("language_breakdown", []),
        )

    if output:
        output.write_text(text, encoding="utf-8")
        console.print(f"[green]Report written to {output}[/green]")
    else:
        if output_format == "json":
            console.print_json(text)
        else:
            console.print(text)
