"""Validate registry layout and resolve physical bindings within a selected environment."""

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ValidationError

from .fields import IDENTIFIER
from .identity import DestinationKey
from .loader import MetadataError, field_path, read_yaml
from .models import Database, DataProduct, DuckDB, Environment, Filesystem


@dataclass(frozen=True)
class ResolvedBindings:
    source_prefix: str
    database: Database
    source_type: Literal["filesystem", "s3"]


@dataclass(frozen=True)
class ResolvedProduct:
    product: DataProduct
    bindings: ResolvedBindings


@dataclass(frozen=True)
class ResolvedRegistry:
    metadata_api_version: Literal["mdp/v1alpha1"]
    environment: str
    products: tuple[ResolvedProduct, ...]


def resolve(product: DataProduct, environment: Environment) -> ResolvedBindings:
    """Resolve portable paths and provider names without contacting storage or a warehouse."""
    source = product.spec.source
    dest = product.spec.destination
    locations = environment.spec.locations
    databases = environment.spec.databases
    if source.location_ref not in locations:
        raise MetadataError(
            f"$.spec.source.location_ref: unknown location {source.location_ref!r} "
            f"in {environment.metadata.name}"
        )
    if dest.database_ref not in databases:
        raise MetadataError(
            f"$.spec.destination.database_ref: unknown database {dest.database_ref!r} "
            f"in {environment.metadata.name}"
        )
    location = locations[source.location_ref]
    base = location.path + "/" if isinstance(location, Filesystem) else location.uri
    return ResolvedBindings(base + source.prefix, databases[dest.database_ref], location.type)


def _input_path(document: object, location: tuple[str | int, ...]) -> str:
    """Map discriminated-union error locations back to the authored YAML."""
    parts: list[str | int] = []
    node = document
    for i, key in enumerate(location):
        if isinstance(node, dict):
            # Pydantic inserts the selected variant before its failing field.
            if (
                key == node.get("type")
                and i + 1 < len(location)
                and (key not in node or location[i + 1] == key)
            ):
                continue
            node = node.get(key)
        elif isinstance(node, list) and isinstance(key, int) and 0 <= key < len(node):
            node = node[key]
        else:
            node = None
        parts.append(key)
    return field_path(tuple(parts))


def _load[T: BaseModel](path: Path, model: type[T]) -> T:
    try:
        document = read_yaml(path)
        return model.model_validate(document)
    except ValidationError as exc:
        lines = [
            f"{path}: {_input_path(document, error['loc'])}: {error['msg']}"
            for error in exc.errors(include_url=False, include_input=False)
        ]
        raise MetadataError("\n".join(sorted(lines))) from exc
    except (MetadataError, OSError) as exc:
        raise MetadataError(f"{path}: {exc}") from exc


def _raise_io(error: OSError) -> None:
    raise error


def _files(root: Path) -> list[Path]:
    if root.is_symlink() or not root.is_dir():
        raise MetadataError(f"{root}: expected a product registry directory")
    files: list[Path] = []
    try:
        for directory, subdirectories, names in root.walk(on_error=_raise_io):
            subdirectories.sort()
            for name in sorted(names):
                path = directory / name
                if path.is_symlink():
                    raise MetadataError(f"{path}: symlinks are forbidden in the registry")
                if path.suffix in {".yaml", ".yml"}:
                    files.append(path)
    except OSError as exc:
        raise MetadataError(f"{root}: cannot scan registry: {exc}") from exc
    if not files:
        raise MetadataError(f"{root}: registry contains no product YAML files")
    return sorted(files)


def _environment(root: Path, name: str) -> Environment:
    if not re.fullmatch(IDENTIFIER, name):
        raise MetadataError(f"--env: invalid environment identifier {name!r}")
    if root.is_symlink():
        raise MetadataError(f"{root}: environment directory must not be a symlink")
    path = root / f"{name}.yaml"
    env = _load(path, Environment)
    if env.metadata.name != name:
        raise MetadataError(f"{path}: $.metadata.name: expected {name!r}")
    return env


def _registry(
    root: Path, environment: Environment | None
) -> tuple[list[DataProduct], list[ResolvedProduct]]:
    resolved: list[ResolvedProduct] = []
    products: list[DataProduct] = []
    identities: dict[str, Path] = {}
    tables: dict[DestinationKey, Path] = {}
    errors: list[str] = []
    for path in _files(root):
        try:
            product = _load(path, DataProduct)
        except MetadataError as exc:
            errors.append(str(exc))
            continue
        expected = Path(product.metadata.domain, product.metadata.name + path.suffix)
        if path.relative_to(root) != expected:
            errors.append(f"{path}: $.metadata: expected registry path {expected}")
        first = identities.setdefault(product.identity, path)
        if first != path:
            errors.append(
                f"{path}: $.metadata: duplicate product {product.identity!r}, first in {first}"
            )
        if environment is not None:
            try:
                binding = resolve(product, environment)
            except MetadataError as exc:
                errors.append(f"{path}: {exc}")
                continue
            db = binding.database
            database = db.path if isinstance(db, DuckDB) else db.database
            dest = product.spec.destination
            key = DestinationKey(db.type, database, dest.schema_name, dest.table)
            first = tables.setdefault(key, path)
            if first != path:
                errors.append(
                    f"{path}: $.spec.destination: table {'.'.join(key)} also targeted by {first}"
                )
            resolved.append(ResolvedProduct(product, binding))
        products.append(product)
    if errors:
        raise MetadataError("\n".join(errors))
    return products, resolved


def validate_registry(root: Path, env: str | None = None) -> list[DataProduct]:
    """Validate all products and optionally check the selected environment."""
    environment = _environment(root.parent / "environments", env) if env is not None else None
    products, _ = _registry(root, environment)
    return products


def resolve_registry(root: Path, env: str) -> ResolvedRegistry:
    """Return each validated definition paired with its checked environment bindings."""
    environment = _environment(root.parent / "environments", env)
    _, resolved = _registry(root, environment)
    return ResolvedRegistry(environment.api_version, environment.metadata.name, tuple(resolved))
