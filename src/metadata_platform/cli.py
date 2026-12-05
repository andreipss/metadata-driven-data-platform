"""Public command-line entry point."""

from importlib.metadata import version
from pathlib import Path
from typing import Annotated

import typer

from metadata_platform.metadata.loader import MetadataError
from metadata_platform.metadata.registry import validate_registry

app = typer.Typer(add_completion=False, rich_markup_mode=None)


@app.callback(invoke_without_command=True)
def main(
    ctx: typer.Context,
    show_version: Annotated[
        bool, typer.Option("--version", help="Print the installed version and exit.")
    ] = False,
) -> None:
    """Work with the data product registry."""
    if show_version:
        typer.echo(f"mdp {version('metadata-driven-data-platform')}")
        raise typer.Exit()
    if ctx.invoked_subcommand is None:
        typer.echo("Run mdp --help for usage.", err=True)
        raise typer.Exit(2)


@app.command()
def validate(
    config: Annotated[Path, typer.Option(help="Product registry directory.")] = Path(
        "configs/data_products"
    ),
    env: Annotated[
        str | None, typer.Option(help="Name in the sibling environments directory.")
    ] = None,
) -> None:
    """Validate data product contracts and optional environment bindings offline."""
    try:
        products = validate_registry(config, env)
    except MetadataError as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(1) from exc
    scope = f" for environment {env}" if env is not None else ""
    typer.echo(f"Validated {len(products)} data product(s){scope}.")
