import json
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest
import yaml
from pydantic import ValidationError

from metadata_platform.compiler.artifacts import canonical_json, read_manifest
from metadata_platform.compiler.build import compile_manifest
from metadata_platform.compiler.models import Manifest
from metadata_platform.compiler.planner import plan
from metadata_platform.metadata.loader import MetadataError
from metadata_platform.metadata.registry import resolve_registry

GOLDENS = Path(__file__).resolve().parents[1] / "fixtures/compiled"


@pytest.mark.parametrize("env", ["local", "dev"])
def test_golden_round_trip(env: str, registry: Path) -> None:
    resolved = resolve_registry(registry, env)
    manifest = compile_manifest(resolved)
    expected = GOLDENS / f"manifest.{env}.json"
    assert canonical_json(manifest).encode("utf-8") == expected.read_bytes()
    assert manifest == read_manifest(expected)
    assert canonical_json(compile_manifest(resolved)) == canonical_json(manifest)
    column = manifest.data_products[0].columns[0]
    with pytest.raises(ValidationError, match="frozen"):
        column.name = "replacement"  # exercise runtime immutability


def test_ordering_and_conflicts(registry: Path, product_doc: dict[str, Any]) -> None:
    product_doc["metadata"]["name"] = "accounts"
    product_doc["spec"]["destination"]["table"] = "accounts"
    (registry / "ecommerce/accounts.yaml").write_text(yaml.safe_dump(product_doc))
    resolved = resolve_registry(registry, "local")
    manifest = compile_manifest(resolved)
    assert [p.identity for p in manifest.data_products] == [
        "ecommerce.accounts",
        "ecommerce.orders",
    ]
    reversed_registry = replace(resolved, products=resolved.products[::-1])
    assert canonical_json(compile_manifest(reversed_registry)) == canonical_json(manifest)
    duplicate = replace(resolved, products=(resolved.products[0],) * 2)
    with pytest.raises(ValidationError, match="identities.*distinct"):
        compile_manifest(duplicate)
    # The pure compiler also rejects conflicting input supplied independently of the loader.
    resolved.products[0].product.spec.destination.table = "orders"
    with pytest.raises(ValidationError, match="destination conflicts"):
        compile_manifest(resolved)


def test_normalized_and_ordered_collections(registry: Path, product_doc: dict[str, Any]) -> None:
    metadata = product_doc["metadata"]
    spec = product_doc["spec"]
    schema = spec["schema"]
    key = ["customer_id", "order_id"]
    schema["primary_key"] = key
    schema["columns"].reverse()
    metadata["description"] = "Café orders"
    quality = spec["quality"]
    quality["checks"].append({"type": "unique", "columns": key.copy()})
    path = registry / "ecommerce/orders.yaml"
    path.write_text(yaml.safe_dump(product_doc, sort_keys=False))
    first = compile_manifest(resolve_registry(registry, "local"))
    product = first.data_products[0]
    assert product.columns[0].name == "updated_at"
    assert product.primary_key == tuple(key)
    assert product.quality.unique == (tuple(key), ("order_id",))
    assert "Café".encode() in canonical_json(first).encode()
    metadata["tags"].reverse()
    quality["checks"][2]["values"].reverse()
    quality["checks"].reverse()
    path.write_text(yaml.safe_dump(product_doc, sort_keys=True))
    assert canonical_json(compile_manifest(resolve_registry(registry, "local"))) == canonical_json(
        first
    )
    key.reverse()
    path.write_text(yaml.safe_dump(product_doc, sort_keys=True))
    assert compile_manifest(resolve_registry(registry, "local")) != first


def test_manual_product_without_optional_policies(
    registry: Path, product_doc: dict[str, Any]
) -> None:
    spec = product_doc["spec"]
    for field in ("quality", "orchestration", "governance"):
        del spec[field]
    del spec["schema"]["primary_key"]
    for c in spec["schema"]["columns"]:
        c["nullable"] = True
    (registry / "ecommerce/orders.yaml").write_text(yaml.safe_dump(product_doc))
    manifest = compile_manifest(resolve_registry(registry, "local"))
    product = manifest.data_products[0]
    assert not product.primary_key and not product.quality.not_null
    assert product.orchestration is None and product.governance is None
    assert [a.kind for a in plan(manifest).products[0].actions] == [
        "source_binding",
        "prepare_destination",
        "ingest_files",
    ]


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("identity", "another.product"),
        ("destination.schema_name", "select"),
        ("destination.table", "UPPER"),
        ("destination.database_path", "/absolute/warehouse"),
        ("source.prefix", "data/../elsewhere/"),
        ("source.provider", "unknown"),
        ("source.password", "secret-marker"),
        ("primary_key", ["missing"]),
        ("primary_key", ["order_id", "order_id"]),
        ("quality.not_null", []),
        ("quality.unique", []),
        ("quality.unique", [["missing"], ["order_id"]]),
        ("quality.freshness.column", "currency"),
        ("quality.accepted_values.0.column", "order_amount"),
        ("quality.accepted_values.0.values", ["USD", "EUR"]),
        ("columns.2.scale", 19),
        ("columns.1.name", "order_id"),
    ],
)
def test_manifest_semantic_validation(field: str, value: object, tmp_path: Path) -> None:
    doc = json.loads((GOLDENS / "manifest.local.json").read_bytes())
    node = doc["data_products"][0]
    *parents, attr = field.split(".")
    for parent in parents:
        node = node[int(parent)] if parent.isdecimal() else node[parent]
    node[attr] = value
    path = tmp_path / "input.json"
    path.write_text(json.dumps(doc))
    with pytest.raises(MetadataError) as err:
        read_manifest(path)
    assert "secret-marker" not in str(err.value)
    assert str(path) in str(err.value)


def test_manifest_versions_and_duplicate_keys(tmp_path: Path) -> None:
    data = (GOLDENS / "manifest.local.json").read_text()
    with pytest.raises(ValidationError, match="manifest_version"):
        Manifest.model_validate_json(
            data.replace('"manifest_version": "1"', '"manifest_version": "2"')
        )
    path = tmp_path / "ambiguous.json"
    path.write_text(data.replace('"identity":', '"identity": "other", "identity":'))
    with pytest.raises(MetadataError, match="duplicate JSON"):
        read_manifest(path)
