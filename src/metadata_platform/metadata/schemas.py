"""Regenerate the versioned contracts from the repository root."""

import json
from pathlib import Path

from .models import DataProduct, Environment


def export_schemas(directory: Path) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    for name, model in (("data-product", DataProduct), ("environment", Environment)):
        schema = model.model_json_schema(by_alias=True, mode="validation")
        schema["$schema"] = "https://json-schema.org/draft/2020-12/schema"
        (directory / f"{name}.schema.json").write_text(
            json.dumps(schema, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )


if __name__ == "__main__":
    export_schemas(Path("schemas/mdp/v1alpha1"))
