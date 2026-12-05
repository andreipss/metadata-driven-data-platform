from typing import Any

import pytest
from pydantic import ValidationError

from metadata_platform.metadata.models import DataProduct, Environment


@pytest.mark.parametrize(
    ("path", "value"),
    [
        ("api_version", "mdp/v2"),
        ("kind", "Environment"),
        ("metadata.naem", "orders"),
        ("metadata.name", "orders;select"),
        ("metadata.domain", "Ecommerce"),
        ("metadata.tags", ["a", "a"]),
        ("metadata.description", "  "),
        ("spec.source.prefix", "../private/"),
        ("spec.source.prefix", "orders"),
        ("spec.source.format", "csv"),
        ("spec.destination.schema", "select"),
        ("spec.ingestion.strategy", "python"),
        ("spec.schema.primary_key", []),
        ("spec.schema.primary_key", ["missing"]),
        ("spec.schema.primary_key", ["order_id", "order_id"]),
        ("spec.schema.columns.0.nullable", True),
        ("spec.schema.columns.0.nullable", "false"),
        ("spec.schema.columns.0.type", "uuid"),
        ("spec.schema.columns.0.scale", 2),
        ("spec.schema.columns.1.name", "order_id"),
        ("spec.schema.columns.2.precision", 39),
        ("spec.schema.columns.2.scale", 19),
        ("spec.schema.columns.2.scale", False),
        ("spec.orchestration", None),
        ("spec.orchestration.retries", "3"),
        ("spec.orchestration.timezone", "EST"),
        ("spec.orchestration.retries", -1),
        ("spec.quality.freshness.column", "currency"),
        ("spec.quality.freshness.max_age_minutes", 0),
        ("spec.quality.checks.0.columns", ["missing"]),
        ("spec.quality.checks.2.values", ["EUR", "EUR"]),
        ("spec.quality.checks.2.values", []),
        ("spec.quality.checks.2.column", "order_amount"),
        ("spec.governance.retention_days", True),
        ("spec.governance.classification", "secret"),
    ],
)
def test_invalid_product(product_doc: dict[str, Any], path: str, value: object) -> None:
    target: Any = product_doc
    *parents, field = path.split(".")
    for parent in parents:
        target = target[int(parent)] if parent.isdecimal() else target[parent]
    target[field] = value
    with pytest.raises(ValidationError):
        DataProduct.model_validate(product_doc)


def test_defaults_and_composite_key(product_doc: dict[str, Any]) -> None:
    del product_doc["metadata"]["tags"]
    spec = product_doc["spec"]
    for field in ("quality", "governance", "orchestration"):
        del spec[field]
    spec["schema"]["primary_key"] = ["order_id", "customer_id"]
    product = DataProduct.model_validate(product_doc)
    assert product.metadata.tags == []
    assert product.spec.quality is None and product.spec.orchestration is None
    assert product.spec.product_schema.primary_key == ["order_id", "customer_id"]
    del spec["schema"]["primary_key"]
    spec["quality"] = {}
    spec["orchestration"] = {"schedule": "*/5 1-3 * * 1,3-5", "timezone": "UTC"}
    product = DataProduct.model_validate(product_doc)
    assert product.spec.product_schema.primary_key is None
    assert product.spec.orchestration and product.spec.orchestration.retries == 0
    assert product.spec.quality and product.spec.quality.checks == []


@pytest.mark.parametrize(
    "schedule",
    [
        "@daily",
        "60 * * * *",
        "* 24 * * *",
        "*/0 * * * *",
        "* * 0 * *",
        "1-0 * * * *",
        "0 * * JAN *",
        "0 * * * 8",
    ],
)
def test_cron_boundaries(product_doc: dict[str, Any], schedule: str) -> None:
    product_doc["spec"]["orchestration"]["schedule"] = schedule
    with pytest.raises(ValidationError, match="cron"):
        DataProduct.model_validate(product_doc)


@pytest.mark.parametrize(
    ("location", "database"),
    [
        ({"type": "filesystem", "path": path}, {"type": "duckdb", "path": "data/db"})
        for path in ("/tmp/x", "x/../y", "a//b", "a/./b", "a\\b", "C:/dir", "x/", "")
    ]
    + [
        ({"type": "s3", "uri": uri}, {"type": "snowflake", "database": "dev"})
        for uri in (
            "https://bucket/a/",
            "s3://user@bucket/",
            "s3://bucket/../",
            "s3://bucket/a/?q=x",
            "s3://bucket/a/#key",
            "s3://foo..bar/",
            "s3://127.0.0.1/",
            "s3://bucket/%2e%2e/",
        )
    ]
    + [
        ({"type": "duckdb", "path": "x"}, {"type": "snowflake", "database": "dev"}),
        ({"type": "filesystem", "path": "x"}, {"type": "duckdb", "path": "x", "database": "dev"}),
    ],
)
def test_environment_binding_shapes(location: dict[str, str], database: dict[str, str]) -> None:
    with pytest.raises(ValidationError):
        Environment.model_validate(
            {
                "kind": "Environment",
                "api_version": "mdp/v1alpha1",
                "metadata": {"name": "dev"},
                "spec": {"locations": {"raw": location}, "databases": {"db": database}},
            }
        )
