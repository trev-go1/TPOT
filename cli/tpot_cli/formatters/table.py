"""Rich table formatting helpers for TPOT CLI output."""

from __future__ import annotations

from typing import Any, Sequence

from rich.console import Console
from rich.table import Table

console = Console()


def render_table(
    title: str,
    columns: list[dict[str, Any]],
    rows: Sequence[dict[str, Any]],
) -> None:
    """Render a Rich table to the console.

    Args:
        title: Table title displayed above the grid.
        columns: List of column specs. Each dict must have a ``key`` (field
            name in the row dict) and ``header`` (display name). Optional
            keys: ``justify`` (left/center/right), ``style``, ``no_wrap``.
        rows: Iterable of dicts — one per row.

    Example::

        render_table(
            title="Traces",
            columns=[
                {"key": "id", "header": "ID", "style": "cyan"},
                {"key": "language", "header": "Lang"},
                {"key": "score", "header": "Score", "justify": "right"},
            ],
            rows=[{"id": "abc", "language": "de", "score": 0.92}],
        )
    """
    table = Table(title=title, show_lines=True)
    for col in columns:
        table.add_column(
            col["header"],
            justify=col.get("justify", "left"),
            style=col.get("style"),
            no_wrap=col.get("no_wrap", False),
        )
    for row in rows:
        table.add_row(*(str(row.get(col["key"], "")) for col in columns))
    console.print(table)


def render_kv(title: str, data: dict[str, Any]) -> None:
    """Render a key/value panel as a two-column table."""
    table = Table(title=title, show_header=False, show_lines=True)
    table.add_column("Key", style="bold cyan", no_wrap=True)
    table.add_column("Value")
    for key, value in data.items():
        table.add_row(key, str(value))
    console.print(table)


def render_status(label: str, status: str) -> None:
    """Print a coloured status badge."""
    colour_map = {
        "running": "yellow",
        "pending": "yellow",
        "completed": "green",
        "succeeded": "green",
        "failed": "red",
        "cancelled": "dim",
    }
    colour = colour_map.get(status.lower(), "white")
    console.print(f"[bold]{label}:[/bold] [{colour}]{status}[/{colour}]")
