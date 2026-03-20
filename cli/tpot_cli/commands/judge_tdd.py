"""tpot judge-tdd -- test-driven development for judge prompts.

Example usage::

    # Start a TDD run to fix a known bug
    tpot judge-tdd --bug "Judge over-scores fluency on short segments" \\
        --category fluency \\
        --failure-traces abc123,def456 \\
        --passing-traces ghi789

    # Code a specific trace as a failure case
    tpot judge-tdd code --trace-id abc123 --type failure \\
        --dimension fluency --expected-max-score 2 \\
        --description "Short segment incorrectly scored 5/5"
"""

from __future__ import annotations

import time
from typing import Optional

import typer
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn

from tpot_cli.api_client import TpotClient
from tpot_cli.formatters.table import render_kv, render_table

app = typer.Typer(
    name="judge-tdd",
    help="Test-driven development for judge prompts.",
)
console = Console()


@app.callback(invoke_without_command=True)
def judge_tdd(
    ctx: typer.Context,
    bug: Optional[str] = typer.Option(
        None, "--bug", help="Description of the judge bug to fix."
    ),
    category: Optional[str] = typer.Option(
        None, "--category", help="Score dimension / category the bug affects."
    ),
    failure_traces: Optional[str] = typer.Option(
        None,
        "--failure-traces",
        help="Comma-separated trace IDs that should fail the current judge.",
    ),
    passing_traces: Optional[str] = typer.Option(
        None,
        "--passing-traces",
        help="Comma-separated trace IDs that should pass the current judge.",
    ),
    max_iterations: int = typer.Option(
        3, "--max-iterations", help="Maximum TDD iterations."
    ),
    auto_pr: bool = typer.Option(
        False, "--auto-pr", help="Automatically create a PR with the fixed prompt."
    ),
) -> None:
    """Run a judge TDD cycle: define failure cases, iterate the prompt until they pass."""
    if bug is None and failure_traces is None:
        console.print(
            "[red]Provide at least --bug or --failure-traces to start a TDD run.[/red]"
        )
        raise typer.Exit(1)

    client: TpotClient = ctx.obj["client"]
    project: str = ctx.obj["project"]

    fail_ids = (
        [t.strip() for t in failure_traces.split(",") if t.strip()]
        if failure_traces
        else []
    )
    pass_ids = (
        [t.strip() for t in passing_traces.split(",") if t.strip()]
        if passing_traces
        else []
    )

    console.print("[bold]Starting judge TDD run...[/bold]")
    run = client.create_judge_tdd(
        project,
        bug=bug,
        category=category,
        failure_trace_ids=fail_ids,
        passing_trace_ids=pass_ids,
        max_iterations=max_iterations,
        auto_pr=auto_pr,
    )
    run_id = run.get("id", run.get("tdd_run_id", "unknown"))
    console.print(f"TDD run [cyan]{run_id}[/cyan] created.")

    # Poll
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        task = progress.add_task("Running TDD iterations...", total=None)
        while True:
            result = client.get_judge_tdd(project, run_id)
            status = result.get("status", "unknown")
            iteration = result.get("current_iteration", "?")
            progress.update(
                task,
                description=f"TDD iteration {iteration} — {status}",
            )
            if status in ("completed", "succeeded", "failed"):
                break
            time.sleep(5)

    if status == "failed":
        console.print("[red]TDD run failed.[/red]")
        if "error" in result:
            console.print(f"[red]{result['error']}[/red]")
        raise typer.Exit(1)

    # Summary
    summary = result.get("summary", {})
    if summary:
        render_kv("TDD Summary", summary)

    test_results = result.get("test_results", [])
    if test_results:
        render_table(
            title="Test Results",
            columns=[
                {"key": "trace_id", "header": "Trace ID", "style": "cyan"},
                {"key": "expected", "header": "Expected", "justify": "center"},
                {"key": "actual", "header": "Actual", "justify": "center"},
                {"key": "passed", "header": "Passed", "justify": "center"},
            ],
            rows=test_results,
        )

    if auto_pr and result.get("pr_url"):
        console.print(f"\n[green]PR created:[/green] {result['pr_url']}")


@app.command("code")
def code_trace(
    ctx: typer.Context,
    trace_id: str = typer.Option(
        ..., "--trace-id", help="Trace ID to code."
    ),
    label_type: str = typer.Option(
        ..., "--type", help="Label type: 'failure' or 'passing'."
    ),
    dimension: Optional[str] = typer.Option(
        None, "--dimension", help="Score dimension this annotation applies to."
    ),
    expected_max_score: Optional[int] = typer.Option(
        None, "--expected-max-score", help="Maximum acceptable score for failures."
    ),
    description: Optional[str] = typer.Option(
        None, "--description", "-d", help="Human description of why this trace is coded."
    ),
) -> None:
    """Code (annotate) a trace as a failure or passing example for judge TDD."""
    client: TpotClient = ctx.obj["client"]
    project: str = ctx.obj["project"]

    result = client.code_trace(
        project,
        trace_id,
        label_type=label_type,
        dimension=dimension,
        expected_max_score=expected_max_score,
        description=description,
    )
    console.print(
        f"[green]Trace {trace_id} coded as [bold]{label_type}[/bold].[/green]"
    )
    if result.get("id"):
        console.print(f"Annotation ID: [cyan]{result['id']}[/cyan]")
