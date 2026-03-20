"""TPOT CLI -- Translation Prompt Optimization Tool.

Usage::

    tpot judge --since 2025-03-13 --language de
    tpot optimize --language fr --max-iterations 5
    tpot sweep --models gpt-4o,claude-3-haiku --sample-size 100
    tpot costs --since 2025-03-01
    tpot report --since 2025-03-01 --format markdown
    tpot status --run-id <uuid>
"""

from __future__ import annotations

from typing import Optional

import typer
from rich.console import Console

from tpot_cli.api_client import TpotClient
from tpot_cli.commands.costs import app as costs_app
from tpot_cli.commands.judge import app as judge_app
from tpot_cli.commands.judge_tdd import app as judge_tdd_app
from tpot_cli.commands.optimize import app as optimize_app
from tpot_cli.commands.replay import app as replay_app
from tpot_cli.commands.report import app as report_app
from tpot_cli.commands.status import app as status_app
from tpot_cli.commands.sweep import app as sweep_app
from tpot_cli.config import load_config

console = Console()

app = typer.Typer(
    name="tpot",
    help="TPOT CLI -- Translation Prompt Optimization Tool.",
    no_args_is_help=True,
)

# Register sub-command apps
app.add_typer(judge_app, name="judge")
app.add_typer(optimize_app, name="optimize")
app.add_typer(replay_app, name="replay")
app.add_typer(sweep_app, name="sweep")
app.add_typer(judge_tdd_app, name="judge-tdd")
app.add_typer(costs_app, name="costs")
app.add_typer(report_app, name="report")
app.add_typer(status_app, name="status")


@app.callback()
def main(
    ctx: typer.Context,
    api_url: Optional[str] = typer.Option(
        None,
        "--api-url",
        envvar="TPOT_API_URL",
        help="TPOT API base URL (default: http://localhost:8000).",
    ),
    project: Optional[str] = typer.Option(
        None,
        "--project",
        "-p",
        envvar="TPOT_PROJECT",
        help="Project slug or ID (default: 'default').",
    ),
) -> None:
    """Global options applied to every sub-command."""
    config = load_config(api_url=api_url, project=project)
    ctx.ensure_object(dict)
    ctx.obj["config"] = config
    ctx.obj["project"] = config.project
    ctx.obj["client"] = TpotClient(config)


if __name__ == "__main__":
    app()
