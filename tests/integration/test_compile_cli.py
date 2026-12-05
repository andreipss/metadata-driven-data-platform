import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest
import yaml
from typer.testing import CliRunner

from metadata_platform.cli import app
from metadata_platform.compiler.artifacts import read_manifest, write_manifest
from metadata_platform.compiler.build import compile_manifest
from metadata_platform.compiler.schema import export_schema
from metadata_platform.metadata.loader import MetadataError
from metadata_platform.metadata.registry import resolve_registry

ROOT = Path(__file__).resolve().parents[2]


def test_fresh_process_checkout_portability(tmp_path: Path, registry: Path) -> None:
    copies = [registry.parent.parent, tmp_path / "another checkout"]
    shutil.copytree(registry.parent, copies[1] / "configs")
    for seed, checkout in enumerate(copies, 1):
        output = subprocess.run(
            [str(Path(sys.executable).with_name("mdp")), "compile", "--env", "local"],
            cwd=checkout,
            env={**os.environ, "PYTHONHASHSEED": str(seed)},
            capture_output=True,
            check=True,
            text=True,
        )
        assert "artifacts/manifest.local.json" in output.stdout and not output.stderr
        assert (checkout / "artifacts/manifest.local.json").read_bytes() == (
            ROOT / "tests/fixtures/compiled/manifest.local.json"
        ).read_bytes()


def test_plan_and_inspect_read_only(
    registry: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def unexpected(*args: object, **kwargs: object) -> None:
        pytest.fail("unexpected network access")

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr("socket.getaddrinfo", unexpected)
    monkeypatch.setattr("socket.socket.connect", unexpected)
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "synthetic-marker")
    before = sorted(tmp_path.rglob("*"))
    args = ["--config", str(registry), "--env", "dev"]
    runner = CliRunner()
    result = runner.invoke(app, ["plan", "--json", *args])
    assert result.exit_code == 0 and not result.stderr
    assert result.stdout == runner.invoke(app, ["plan", "--json", *args]).stdout
    assert "synthetic-marker" not in result.stdout
    product_plan = json.loads(result.stdout)["products"][0]
    assert product_plan["identity"] == "ecommerce.orders"
    assert [(a["kind"], a["status"]) for a in product_plan["actions"]] == [
        ("source_binding", "resolved"),
        ("prepare_destination", "deferred"),
        ("ingest_files", "deferred"),
        ("schedule_runs", "deferred"),
        ("check_quality", "deferred"),
        ("apply_governance", "deferred"),
    ]
    text_plan = runner.invoke(app, ["plan", *args])
    assert text_plan.exit_code == 0 and "desired state only" in text_plan.stdout
    assert "[deferred] Prepare snowflake relation ecommerce_dev / bronze.orders" in text_plan.stdout
    inspect = runner.invoke(app, ["inspect", "ecommerce.orders", *args])
    assert inspect.exit_code == 0 and not inspect.stderr
    golden = ROOT / "tests/fixtures/compiled/manifest.dev.json"
    assert json.loads(inspect.stdout) == json.loads(golden.read_bytes())["data_products"][0]
    assert sorted(tmp_path.rglob("*")) == before
    out = tmp_path / "output"
    compile_result = runner.invoke(app, ["compile", "--output-dir", str(out), *args])
    assert compile_result.exit_code == 0
    assert (out / golden.name).read_bytes() == golden.read_bytes()


def test_invalid_registry_preserves_last_good_output(
    registry: Path, tmp_path: Path, product_doc: dict[str, Any]
) -> None:
    out = tmp_path / "out"
    args = ["--config", str(registry), "--env", "local"]
    compile_args = ["compile", "--output-dir", str(out), *args]
    runner = CliRunner()
    assert runner.invoke(app, compile_args).exit_code == 0
    path = out / "manifest.local.json"
    previous = path.read_bytes()
    product_doc["metadata"]["name"] = "returns"
    other = registry / "ecommerce/returns.yaml"
    other.write_text(yaml.safe_dump(product_doc))
    for command in [compile_args, ["inspect", "ecommerce.orders", *args], ["plan", *args]]:
        result = runner.invoke(app, command)
        assert result.exit_code == 1 and not result.stdout
        assert (
            "returns.yaml: $.spec.destination" in result.stderr and "orders.yaml" in result.stderr
        )
    assert path.read_bytes() == previous
    product_doc["spec"]["destination"]["table"] = "returns"
    other.write_text(yaml.safe_dump(product_doc))
    assert runner.invoke(app, compile_args).exit_code == 0
    assert len(read_manifest(path).data_products) == 2
    other.unlink()
    assert runner.invoke(app, compile_args).exit_code == 0
    assert path.read_bytes() == previous
    other.write_text("api_version: mdp/new")
    result = runner.invoke(app, compile_args)
    assert result.exit_code == 1 and "$.api_version" in result.stderr and not result.stdout
    assert path.read_bytes() == previous


@pytest.mark.parametrize(
    ("args", "code", "message"),
    [
        (["inspect", "missing.orders", "--env", "local"], 1, "Unknown product"),
        (["plan", "--env", "missing"], 1, "missing.yaml"),
        (["compile", "--env", "../local"], 1, "invalid environment identifier"),
        (["compile"], 2, "--env"),
        (["inspect", "--env", "local"], 2, "IDENTITY"),
    ],
)
def test_cli_errors(registry: Path, args: list[str], code: int, message: str) -> None:
    result = CliRunner().invoke(app, [*args, "--config", str(registry)])
    assert result.exit_code == code and message.lower() in result.stderr.lower()
    assert not result.stdout


def test_output_ownership(registry: Path, tmp_path: Path) -> None:
    manifest = compile_manifest(resolve_registry(registry, "local"))
    out = tmp_path / "generated"
    out.mkdir()
    authored = out / "transform.sql"
    authored.write_text("select 1")
    target = out / "manifest.local.json"
    target.write_text("{}")
    with pytest.raises(MetadataError, match="Field required"):
        write_manifest(manifest, out)
    assert target.read_text() == "{}"
    target.write_bytes((ROOT / "tests/fixtures/compiled/manifest.dev.json").read_bytes())
    with pytest.raises(MetadataError, match="belongs to dev"):
        write_manifest(manifest, out)
    target.unlink()
    target.symlink_to(authored)
    with pytest.raises(MetadataError, match="regular manifest"):
        write_manifest(manifest, out)
    assert authored.read_text() == "select 1"
    alias = tmp_path / "alias"
    alias.symlink_to(out, target_is_directory=True)
    for unsafe in (alias / "child", out / ".." / "escape"):
        with pytest.raises(MetadataError, match="traversal or a symlink"):
            write_manifest(manifest, unsafe)
    result = CliRunner().invoke(
        app, ["compile", "--env", "local", "--config", str(registry), "--output-dir", str(authored)]
    )
    assert result.exit_code == 1 and not result.stdout and "cannot publish" in result.stderr


def test_interrupted_publication(
    registry: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    manifest = compile_manifest(resolve_registry(registry, "local"))
    directory = tmp_path / "generated"
    path = write_manifest(manifest, directory)
    before = path.read_bytes()

    def fail(source: Path, dest: Path) -> None:
        assert source.parent == dest.parent
        raise OSError("injected replace failure")

    monkeypatch.setattr(os, "replace", fail)
    with pytest.raises(MetadataError, match="injected replace failure"):
        write_manifest(manifest, directory)
    assert path.read_bytes() == before and list(directory.iterdir()) == [path]


def test_manifest_schema_drift(tmp_path: Path) -> None:
    generated = tmp_path / "schema.json"
    export_schema(generated)
    assert (
        generated.read_bytes() == (ROOT / "schemas/manifest/v1/manifest.schema.json").read_bytes()
    )


def test_invalid_model_copy_cannot_publish(registry: Path, tmp_path: Path) -> None:
    manifest = compile_manifest(resolve_registry(registry, "local"))
    invalid = manifest.model_copy(update={"environment": "../escape"})
    with pytest.raises(MetadataError, match="environment"):
        write_manifest(invalid, tmp_path / "out")
    assert not (tmp_path / "out").exists()
