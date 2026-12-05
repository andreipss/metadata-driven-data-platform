"""Public command-line entry point."""

from importlib.metadata import version
from typing import Annotated

import typer

app = typer.Typer(add_completion=False, rich_markup_mode=None)


@app.command()
def main(
    show_version: Annotated[
        bool, typer.Option("--version", help="Print the installed version and exit.")
    ] = False,
) -> None:
    """Inspect the metadata-driven data platform CLI."""
    if show_version:
        typer.echo(f"mdp {version('metadata-driven-data-platform')}")
    else:
        typer.echo("Run mdp --help for usage.", err=True)
        raise typer.Exit(2)
