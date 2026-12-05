import json
from pathlib import Path
from typing import Any

import pytest
import yaml
from typer.testing import CliRunner

from metadata_platform.cli import app
from metadata_platform.metadata.loader import MetadataError, read_yaml
from metadata_platform.metadata.models import DataProduct, Environment
from metadata_platform.metadata.registry import resolve, validate_registry
from metadata_platform.metadata.schemas import export_schemas


@pytest.mark.parametrize(
    ("env", "prefix", "provider"),
    [
        ("local", "data/landing/orders/", "duckdb"),
        ("dev", "s3://example-mdp-dev-landing/ecommerce/orders/", "snowflake"),
    ],
)
def test_environment_resolution(registry: Path, env: str, prefix: str, provider: str) -> None:
    (product,) = validate_registry(registry, env)
    assert product.identity == "ecommerce.orders"
    environment = Environment.model_validate(
        read_yaml(registry.parent / "environments" / f"{env}.yaml")
    )
    binding = resolve(product, environment)
    assert binding.source_prefix == prefix
    assert binding.database.type == provider
    assert product.spec.source.location_ref == "ecommerce_raw"


def test_duplicate_identity_and_path_mismatch(registry: Path) -> None:
    first = registry / "ecommerce/orders.yaml"
    copy = registry / "ecommerce/orders_copy.yaml"
    copy.write_bytes(first.read_bytes())
    with pytest.raises(MetadataError) as err:
        validate_registry(registry)
    assert f"{copy}: $.metadata: expected registry path ecommerce/orders.yaml" in str(err.value)
    assert f"duplicate product 'ecommerce.orders', first in {first}" in str(err.value)


def test_collisions_use_resolved_binding(registry: Path, product_doc: dict[str, Any]) -> None:
    product_doc["metadata"]["name"] = "returns"
    product_doc["spec"]["destination"]["database_ref"] = "other"
    (registry / "ecommerce/returns.yaml").write_text(yaml.safe_dump(product_doc))
    env_path = registry.parent / "environments/local.yaml"
    env = yaml.safe_load(env_path.read_text())
    databases = env["spec"]["databases"]
    databases["other"] = dict(databases["ecommerce"])
    env_path.write_text(yaml.safe_dump(env))
    assert len(validate_registry(registry)) == 2
    with pytest.raises(
        MetadataError, match=r"returns.yaml: \$.spec.destination: table .*orders.yaml"
    ):
        validate_registry(registry, "local")
    databases["other"]["path"] = "data/returns.duckdb"
    env_path.write_text(yaml.safe_dump(env))
    assert len(validate_registry(registry, "local")) == 2


@pytest.mark.parametrize(
    ("field", "section"), [("location_ref", "source"), ("database_ref", "destination")]
)
def test_missing_reference(
    registry: Path, product_doc: dict[str, Any], field: str, section: str
) -> None:
    product_doc["spec"][section][field] = "unknown"
    (registry / "ecommerce/orders.yaml").write_text(yaml.safe_dump(product_doc))
    assert validate_registry(registry)
    with pytest.raises(MetadataError, match=field):
        validate_registry(registry, "local")


def test_env_selection(registry: Path) -> None:
    p = registry.parent / "environments/local.yaml"
    p.write_text(p.read_text().replace("name: local", "name: wrong"))
    assert validate_registry(registry, "dev")
    for env, message in [
        ("local", "metadata.name"),
        ("../local", "identifier"),
        ("missing", "regular YAML file"),
    ]:
        with pytest.raises(MetadataError, match=message):
            validate_registry(registry, env)


def test_symlinks_and_empty_registries(registry: Path, tmp_path: Path) -> None:
    with pytest.raises(MetadataError, match="directory"):
        validate_registry(tmp_path / "missing")
    alias = registry / "link"
    alias.symlink_to(tmp_path, target_is_directory=True)
    with pytest.raises(MetadataError, match="symlinks"):
        validate_registry(registry)
    alias.unlink()
    (registry / "ecommerce/orders.yaml").unlink()
    with pytest.raises(MetadataError, match="no product"):
        validate_registry(registry)


def test_validate_cli(registry: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(registry.parent.parent)
    runner = CliRunner()
    before = sorted(Path(".").rglob("*"))
    result = runner.invoke(app, ["validate", "--env", "local"])
    assert (
        result.exit_code == 0
        and result.stdout == "Validated 1 data product(s) for environment local.\n"
    )
    assert sorted(Path(".").rglob("*")) == before
    for name in ("zzz", "aaa"):
        (registry / f"{name}.yaml").write_text("kind: unknown")
    results = [runner.invoke(app, ["validate", "--config", str(registry)]) for _ in range(2)]
    assert results[0].exit_code == 1 and not results[0].stdout
    errors = results[0].stderr
    assert errors == results[1].stderr and errors.index("aaa.yaml") < errors.index("zzz.yaml")
    assert "$.kind" in errors and "$.api_version" in errors
    assert runner.invoke(app, ["validate", "--env"]).exit_code == 2


def test_schema_drift(tmp_path: Path) -> None:
    export_schemas(tmp_path)
    checked_in = Path(__file__).resolve().parents[2] / "schemas/mdp/v1alpha1"
    assert {p.name for p in tmp_path.iterdir()} == {p.name for p in checked_in.iterdir()}
    for p in tmp_path.iterdir():
        assert p.read_bytes() == (checked_in / p.name).read_bytes()
        assert json.loads(p.read_bytes())["additionalProperties"] is False
    assert "schema" in DataProduct.model_json_schema()["$defs"]["ProductSpec"]["properties"]


def test_validation_never_opens_data_or_network(
    registry: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def unexpected(*args: object, **kwargs: object) -> None:
        pytest.fail("validation attempted network access")

    monkeypatch.setattr("socket.getaddrinfo", unexpected)
    monkeypatch.setattr("socket.socket.connect", unexpected)
    assert not (registry.parent.parent / "data").exists()
    assert validate_registry(registry, "local")
    assert validate_registry(registry, "dev")
    assert not (registry.parent.parent / "data").exists()


def test_environment_rejects_bad_reference_keys_and_unknown_fields(registry: Path) -> None:
    path = registry.parent / "environments/local.yaml"
    doc = yaml.safe_load(path.read_text())
    doc["spec"]["locations"]["UPPER"] = {"type": "filesystem", "path": "ok"}
    doc["spec"]["unexpected"] = True
    path.write_text(yaml.safe_dump(doc))
    with pytest.raises(MetadataError) as err:
        validate_registry(registry, "local")
    assert str(path) in str(err.value)
    assert "$.spec.unexpected" in str(err.value)
    assert "$.spec.locations.UPPER" in str(err.value)


def test_cli_cross_field_diagnostic(registry: Path, product_doc: dict[str, Any]) -> None:
    target = registry / "ecommerce/orders.yaml"
    product_doc["spec"]["quality"]["freshness"]["column"] = "currency"
    target.write_text(yaml.safe_dump(product_doc))
    result = CliRunner().invoke(app, ["validate", "--config", str(registry)])
    assert result.exit_code == 1
    assert f"{target}: $.spec.quality.freshness.column:" in result.stderr
    assert "timestamp" in result.stderr and not result.stdout


def test_union_error_points_to_authored_field(registry: Path, product_doc: dict[str, Any]) -> None:
    target = registry / "ecommerce/orders.yaml"
    product_doc["spec"]["schema"]["columns"][0]["nullable"] = "false"
    target.write_text(yaml.safe_dump(product_doc))
    result = CliRunner().invoke(app, ["validate", "--config", str(registry)])
    assert result.exit_code == 1
    assert f"{target}: $.spec.schema.columns[0].nullable:" in result.stderr
