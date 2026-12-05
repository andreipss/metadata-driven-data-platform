"""Canonical JSON and single-file, same-directory publication for manifest v1."""

import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

from pydantic import BaseModel, ValidationError
from pydantic_core import PydanticSerializationError

from metadata_platform.metadata.loader import MetadataError, field_path

from .models import Manifest


def canonical_json(model: BaseModel) -> str:
    return (
        json.dumps(
            model.model_dump(mode="json", warnings="error"),
            ensure_ascii=False,
            sort_keys=True,
            indent=2,
            allow_nan=False,
        )
        + "\n"
    )


def _distinct_keys(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON object key")
        result[key] = value
    return result


def read_manifest(path: Path) -> Manifest:
    """Read UTF-8 JSON, reject ambiguous keys and validate structure and semantic invariants."""
    try:
        if not path.is_file() or path.is_symlink():
            raise ValueError("expected a regular manifest file")
        document = path.read_text(encoding="utf-8")
        json.loads(document, object_pairs_hook=_distinct_keys)
        return Manifest.model_validate_json(document)
    except ValidationError as exc:
        error = exc.errors(include_input=False, include_url=False)[0]
        raise MetadataError(f"{path}: {field_path(error['loc'])}: {error['msg']}") from exc
    except (ValueError, OSError, RecursionError) as exc:
        raise MetadataError(f"{path}: {exc}") from exc


def write_manifest(manifest: Manifest, directory: Path) -> Path:
    """Replace only the reserved artifact for this environment after successful compilation."""
    # Pydantic's model_copy(update=...) can bypass validation, even on a frozen instance.
    try:
        payload = canonical_json(manifest).encode("utf-8")
        validated = Manifest.model_validate_json(payload)
    except ValidationError as exc:
        error = exc.errors(include_input=False, include_url=False)[0]
        raise MetadataError(
            f"invalid manifest: {field_path(error['loc'])}: {error['msg']}"
        ) from exc
    except (ValueError, PydanticSerializationError) as exc:
        raise MetadataError("cannot serialize manifest as canonical UTF-8 JSON") from exc
    path = directory / f"manifest.{validated.environment}.json"
    temporary: Path | None = None
    try:
        if ".." in directory.parts or any(p.is_symlink() for p in (directory, *directory.parents)):
            raise MetadataError(f"{directory}: output directory contains traversal or a symlink")
        directory.mkdir(parents=True, exist_ok=True)
        if path.is_symlink() or path.exists():
            existing = read_manifest(path)
            if validated.environment != existing.environment:
                raise MetadataError(f"{path}: existing manifest belongs to {existing.environment}")
        with NamedTemporaryFile(dir=directory, prefix=".mdp-", delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(payload)
        os.replace(temporary, path)
    except OSError as exc:
        raise MetadataError(f"{path}: cannot publish manifest: {exc}") from exc
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
    return path
