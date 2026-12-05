"""Public command-line entry point."""

from importlib.metadata import version
from pathlib import Path
from typing import Annotated

import typer
from pydantic import ValidationError

from metadata_platform.compiler.artifacts import canonical_json, write_manifest
from metadata_platform.compiler.build import compile_manifest
from metadata_platform.compiler.models import Manifest
from metadata_platform.compiler.planner import plan, render_plan
from metadata_platform.metadata.loader import MetadataError, field_path
from metadata_platform.metadata.registry import resolve_registry, validate_registry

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


RegistryOption = Annotated[Path, typer.Option(help="Product registry directory.")]
EnvironmentOption = Annotated[str, typer.Option(help="Name in the sibling environments directory.")]
DEFAULT_REGISTRY = Path("configs/data_products")


@app.command()
def validate(
    config: RegistryOption = DEFAULT_REGISTRY,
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


def _manifest(config: Path, env: str) -> Manifest:
    try:
        return compile_manifest(resolve_registry(config, env))
    except MetadataError as exc:
        typer.echo(f"Environment {env}: {exc}", err=True)
        raise typer.Exit(1) from exc
    except ValidationError as exc:
        error = exc.errors(include_input=False, include_url=False)[0]
        typer.echo(f"Environment {env}: {field_path(error['loc'])}: {error['msg']}", err=True)
        raise typer.Exit(1) from exc


@app.command("compile")
def compile_command(
    env: EnvironmentOption,
    config: RegistryOption = DEFAULT_REGISTRY,
    output_dir: Annotated[Path, typer.Option(help="Generated manifest directory.")] = Path(
        "artifacts"
    ),
) -> None:
    """Compile the selected environment and atomically publish its manifest."""
    manifest = _manifest(config, env)
    try:
        path = write_manifest(manifest, output_dir)
    except MetadataError as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(1) from exc
    typer.echo(f"Compiled {len(manifest.data_products)} product(s) for {env} to {path}.")


@app.command("plan")
def plan_command(
    env: EnvironmentOption,
    config: RegistryOption = DEFAULT_REGISTRY,
    as_json: Annotated[bool, typer.Option("--json", help="Print structured plan JSON.")] = False,
) -> None:
    """Describe intended capabilities and deferred actions offline."""
    logical_plan = plan(_manifest(config, env))
    if as_json:
        typer.echo(canonical_json(logical_plan), nl=False)
    else:
        typer.echo(render_plan(logical_plan))


@app.command()
def inspect(
    identity: str, env: EnvironmentOption, config: RegistryOption = DEFAULT_REGISTRY
) -> None:
    """Print one compiled product as JSON by its canonical domain.name."""
    manifest = _manifest(config, env)
    for product in manifest.data_products:
        if product.identity == identity:
            typer.echo(canonical_json(product), nl=False)
            return
    typer.echo(
        f"Unknown product {identity!r} in environment {env}. Check domain.name in {config}.",
        err=True,
    )
    raise typer.Exit(1)
