"""tpot replay -- replay traces through a candidate prompt.

Example usage::

    # Replay German traces through a local prompt file
    tpot replay --prompt-file ./prompts/de_v2.txt --language de --sample-size 50

    # Replay with a specific prompt type
    tpot replay --prompt-file ./system.txt --prompt-type system --sample-size 100
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

import typer
from rich.console import Console

from tpot_cli.api_client import TpotClient
from tpot_cli.formatters.table import render_kv, render_table

app = typer.Typer(name="replay", help="Replay traces through a candidate prompt.")
console = Console()


@app.callback(invoke_without_command=True)
def replay(
    ctx: typer.Context,
    prompt_file: Path = typer.Option(
        ...,
        "--prompt-file",
        "-f",
        help="Path to the candidate prompt file.",
        exists=True,
        readable=True,
    ),
    prompt_type: Optional[str] = typer.Option(
        None, "--prompt-type", help="Prompt type (e.g. system, user)."
    ),
    language: Optional[str] = typer.Option(
        None, "--language", "-l", help="Filter replay to a specific language."
    ),
    sample_size: int = typer.Option(
        50, "--sample-size", "-n", help="Number of traces to replay."
    ),
) -> None:
    """Read a prompt from a file and replay sampled traces through it.

    Compares the candidate prompt output against the original, surfacing
    score deltas per dimension.
    """
    client: TpotClient = ctx.obj["client"]
    project: str = ctx.obj["project"]

    prompt_text = prompt_file.read_text(encoding="utf-8")
    console.print(
        f"[bold]Replaying[/bold] {sample_size} traces through "
        f"[cyan]{prompt_file.name}[/cyan]..."
    )

    # Call the replay endpoint (placeholder — actual endpoint TBD)
    try:
        resp = client._client.post(
            f"/api/v1/projects/{project}/replay",
            json={
                "prompt": prompt_text,
                "prompt_type": prompt_type,
                "language": language,
                "sample_size": sample_size,
            },
        )
        resp.raise_for_status()
        result = resp.json()
    except Exception as exc:
        console.print(f"[red]Replay request failed: {exc}[/red]")
        raise typer.Exit(1)

    # Display comparison
    summary = result.get("summary", {})
    if summary:
        render_kv("Replay Summary", summary)

    comparison = result.get("comparison", [])
    if comparison:
        render_table(
            title="Score Comparison (Original vs Candidate)",
            columns=[
                {"key": "dimension", "header": "Dimension", "style": "cyan"},
                {"key": "original", "header": "Original", "justify": "right"},
                {"key": "candidate", "header": "Candidate", "justify": "right"},
                {"key": "delta", "header": "Delta", "justify": "right"},
            ],
            rows=comparison,
        )
    else:
        console.print("[yellow]No comparison data returned.[/yellow]")
