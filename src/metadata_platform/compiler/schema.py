"""Export the validation schema for the public manifest contract."""

import json
from pathlib import Path

from .models import Manifest


def export_schema(path: Path) -> None:
    schema = Manifest.model_json_schema(mode="validation")
    schema["$schema"] = "https://json-schema.org/draft/2020-12/schema"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes((json.dumps(schema, indent=2, sort_keys=True) + "\n").encode("utf-8"))


if __name__ == "__main__":
    export_schema(Path("schemas/manifest/v1/manifest.schema.json"))
