"""The `steer` CLI — S0 bootstrap.

Only `version` and `--version` exist in S0-01. The task, evidence, review, status
and doctor commands land in S0-03 under the approved plan; they are intentionally
not stubbed here so a missing command is obvious rather than silently empty.
"""

from __future__ import annotations

import typer

from steerme import __version__

app = typer.Typer(
    add_completion=False,
    no_args_is_help=True,
    help="SteerMe v1 kit CLI. S0 bootstrap: only `version` is implemented.",
)


@app.callback(invoke_without_command=True)
def main(
    ctx: typer.Context,
    show_version: bool = typer.Option(
        False,
        "--version",
        help="Print the kit version and exit.",
        is_eager=True,
    ),
) -> None:
    """SteerMe v1 kit CLI."""
    if show_version:
        typer.echo(__version__)
        raise typer.Exit()
    if ctx.invoked_subcommand is None:
        typer.echo(ctx.get_help())


@app.command()
def version() -> None:
    """Print the kit version."""
    typer.echo(__version__)
