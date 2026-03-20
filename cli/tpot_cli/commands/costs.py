"""tpot costs -- view cost metrics.

Example usage::

    # Show costs for the last 30 days
    tpot costs --since 2025-02-18

    # Group by model and language, output as JSON
    tpot costs --since 2025-03-01 --group-by model,language --format json
"""

from __future__ import annotations

import json
from typing import Optional

import typer
from rich.console import Console

from tpot_cli.api_client import TpotClient
from tpot_cli.formatters.table import render_table

app = typer.Typer(name="costs", help="View cost metrics for a project.")
console = Console()


@app.callback(invoke_without_command=True)
def costs(
    ctx: typer.Context,
    since: Optional[str] = typer.Option(
        None, "--since", help="Start date (ISO 8601)."
    ),
    group_by: Optional[str] = typer.Option(
        None, "--group-by", help="Comma-separated fields to group by (e.g. model,language)."
    ),
    output_format: str = typer.Option(
        "table", "--format", help="Output format: table or json."
    ),
) -> None:
    """Fetch and display cost metrics."""
    client: TpotClient = ctx.obj["client"]
    project: str = ctx.obj["project"]

    result = client.get_cost_metrics(
        project,
        since=since,
        group_by=group_by,
    )

    if output_format == "json":
        console.print_json(json.dumps(result, indent=2, default=str))
        return

    rows = result.get("rows", result.get("data", []))
    if not rows:
        console.print("[yellow]No cost data found.[/yellow]")
        raise typer.Exit(0)

    # Infer columns from the first row
    col_keys = list(rows[0].keys())
    columns = [
        {
            "key": k,
            "header": k.replace("_", " ").title(),
            "justify": "right" if k in ("cost", "total_cost", "tokens", "traces") else "left",
        }
        for k in col_keys
    ]
    render_table(title="Cost Metrics", columns=columns, rows=rows)
