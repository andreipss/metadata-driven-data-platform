"""Read a bounded, single YAML document with string keys and safe scalar types."""

from pathlib import Path

import yaml
from yaml.constructor import SafeConstructor
from yaml.events import AliasEvent, CollectionEndEvent, CollectionStartEvent
from yaml.nodes import MappingNode, Node, ScalarNode, SequenceNode

MAX_BYTES = 1024 * 1024
MAX_DEPTH = 64
TAG = "tag:yaml.org,2002:"
SCALAR_TAGS = {TAG + tag for tag in ("str", "null", "bool", "int", "float")}


class MetadataError(ValueError):
    """A user-facing metadata diagnostic."""


def field_path(parts: tuple[str | int, ...]) -> str:
    result = "$"
    for part in parts:
        result += f"[{part}]" if isinstance(part, int) else f".{part}"
    return result


def _at(node: Node, path: tuple[str | int, ...], message: str) -> MetadataError:
    return MetadataError(f"{field_path(path)} (line {node.start_mark.line + 1}): {message}")


def _read_node(constructor: SafeConstructor, node: Node, path: tuple[str | int, ...]) -> object:
    if isinstance(node, MappingNode) and node.tag == TAG + "map":
        mapping: dict[str, object] = {}
        for key, child in node.value:
            if key.tag == TAG + "merge":
                raise _at(key, path, "YAML merge keys are forbidden")
            if not isinstance(key, ScalarNode) or key.tag != TAG + "str":
                raise _at(key, path, "mapping keys must be strings")
            child_path = (*path, key.value)
            if key.value in mapping:
                raise _at(key, child_path, "duplicate mapping key")
            mapping[key.value] = _read_node(constructor, child, child_path)
        return mapping
    if isinstance(node, SequenceNode) and node.tag == TAG + "seq":
        return [_read_node(constructor, item, (*path, i)) for i, item in enumerate(node.value)]
    if isinstance(node, ScalarNode) and node.tag in SCALAR_TAGS:
        try:
            return constructor.construct_object(node)
        except (ValueError, KeyError, IndexError, OverflowError) as exc:
            raise _at(node, path, "invalid YAML scalar") from exc
    raise _at(node, path, f"unsupported YAML tag or node type {node.tag!r}")


def read_yaml(path: Path) -> object:
    """Load a registry file without following a file symlink or expanding aliases."""
    if path.is_symlink() or not path.is_file():
        raise MetadataError("expected a regular YAML file")
    with path.open("rb") as stream:
        raw = stream.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise MetadataError(f"document exceeds {MAX_BYTES} bytes")
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise MetadataError(f"invalid UTF-8 at byte {exc.start}") from exc

    try:
        depth = 0
        for event in yaml.parse(text, Loader=yaml.SafeLoader):
            if isinstance(event, AliasEvent):
                where = f"line {event.start_mark.line + 1}: " if event.start_mark else ""
                raise MetadataError(where + "YAML aliases are forbidden")
            if isinstance(event, CollectionStartEvent):
                depth += 1
                if depth > MAX_DEPTH:
                    raise MetadataError(f"document exceeds {MAX_DEPTH} nested collections")
            elif isinstance(event, CollectionEndEvent):
                depth -= 1
        root = yaml.compose(text, Loader=yaml.SafeLoader)
        if not isinstance(root, MappingNode):
            raise MetadataError("$: expected one YAML mapping")
        return _read_node(SafeConstructor(), root, ())
    except yaml.MarkedYAMLError as exc:
        mark = exc.problem_mark
        where = f"line {mark.line + 1}, column {mark.column + 1}: " if mark else ""
        raise MetadataError(where + (exc.problem or "invalid YAML document")) from exc
    except yaml.YAMLError as exc:
        raise MetadataError(f"invalid YAML: {exc}") from exc
