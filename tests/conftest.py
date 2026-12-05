"""Fresh copies of the published registry for each mutation test."""

import shutil
from pathlib import Path
from typing import Any

import pytest
import yaml

CONFIGS = Path(__file__).resolve().parents[1] / "configs"


@pytest.fixture
def product_doc() -> dict[str, Any]:
    value = yaml.safe_load((CONFIGS / "data_products/ecommerce/orders.yaml").read_text())
    assert isinstance(value, dict)
    return value


@pytest.fixture
def registry(tmp_path: Path) -> Path:
    return Path(shutil.copytree(CONFIGS, tmp_path / "configs")) / "data_products"
