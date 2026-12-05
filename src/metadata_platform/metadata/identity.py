"""Portable identity rules shared by registry resolution and compiled consumers."""

from typing import NamedTuple


def product_identity(domain: str, name: str) -> str:
    return f"{domain}.{name}"


class DestinationKey(NamedTuple):
    """Lexical identity within one environment, after Phase 1 identifier validation."""

    provider: str
    database: str
    schema: str
    table: str
