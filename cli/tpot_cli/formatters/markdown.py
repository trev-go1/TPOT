"""Markdown report formatting helpers for TPOT CLI."""

from __future__ import annotations

from typing import Any, Sequence


def md_heading(text: str, level: int = 1) -> str:
    """Return a markdown heading."""
    return f"{'#' * level} {text}"


def md_table(columns: list[str], rows: Sequence[dict[str, Any]]) -> str:
    """Build a markdown table string.

    Args:
        columns: List of column header names (must match keys in row dicts).
        rows: Sequence of row dicts.

    Returns:
        Multi-line markdown table string.
    """
    if not columns:
        return ""
    header = "| " + " | ".join(columns) + " |"
    separator = "| " + " | ".join("---" for _ in columns) + " |"
    lines = [header, separator]
    for row in rows:
        cells = " | ".join(str(row.get(c, "")) for c in columns)
        lines.append(f"| {cells} |")
    return "\n".join(lines)


def md_section(title: str, body: str, level: int = 2) -> str:
    """Return a markdown section with heading and body."""
    return f"{md_heading(title, level)}\n\n{body}"


def build_quality_report(
    project: str,
    period: str,
    summary: dict[str, Any],
    dimension_scores: Sequence[dict[str, Any]],
    language_breakdown: Sequence[dict[str, Any]],
) -> str:
    """Build a full markdown quality report.

    Args:
        project: Project name or slug.
        period: Human-readable date range string.
        summary: Dict with aggregate metrics (e.g. mean_score, trace_count).
        dimension_scores: Per-dimension score rows.
        language_breakdown: Per-language score rows.

    Returns:
        Complete markdown report as a string.
    """
    parts: list[str] = []

    parts.append(md_heading(f"TPOT Quality Report — {project}"))
    parts.append(f"**Period**: {period}\n")

    # Summary
    summary_lines = "\n".join(f"- **{k}**: {v}" for k, v in summary.items())
    parts.append(md_section("Summary", summary_lines))

    # Dimension scores
    if dimension_scores:
        dim_table = md_table(
            list(dimension_scores[0].keys()), dimension_scores
        )
        parts.append(md_section("Scores by Dimension", dim_table))

    # Language breakdown
    if language_breakdown:
        lang_table = md_table(
            list(language_breakdown[0].keys()), language_breakdown
        )
        parts.append(md_section("Scores by Language", lang_table))

    return "\n\n".join(parts) + "\n"
