from pathlib import Path

import pytest

from metadata_platform.metadata.loader import MAX_BYTES, MetadataError, read_yaml


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("spec:\n  tags: 1\n  tags: 2", r"\$\.spec.tags .*line 3.*duplicate"),
        ("x: &x [item]\ny: *x", "aliases"),
        ("spec:\n  <<: {name: x}", "merge"),
        ("x: !custom 1", "unsupported YAML tag"),
        ("x: !!python/object/apply:builtins.print []", "unsupported"),
        ("x: !!bool invalid", "invalid YAML scalar"),
        ("x: !!int ''", "invalid YAML scalar"),
        ("---\nname: one\n---\nname: two", "another document"),
        ("true: 1", "keys must be strings"),
        ("[]", "expected one YAML mapping"),
        ("", "expected one YAML mapping"),
        ("x: [", "line"),
        ("x: " + "[" * 65 + "]" * 65, "nested collections"),
    ],
)
def test_yaml_diagnostics(tmp_path: Path, text: str, message: str) -> None:
    path = tmp_path / "input.yaml"
    path.write_text(text)
    with pytest.raises(MetadataError, match=message):
        read_yaml(path)


def test_input_limits(tmp_path: Path) -> None:
    path = tmp_path / "input.yaml"
    path.write_bytes(b"\xff")
    with pytest.raises(MetadataError, match="UTF-8"):
        read_yaml(path)
    path.write_bytes(b" " * (MAX_BYTES + 1))
    with pytest.raises(MetadataError, match="bytes"):
        read_yaml(path)
