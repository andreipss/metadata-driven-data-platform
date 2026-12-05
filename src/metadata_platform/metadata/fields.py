"""Shared input constraints for mdp/v1alpha1."""

import re
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, field_validator
from pydantic.json_schema import SkipJsonSchema

IDENTIFIER = r"^[a-z][a-z0-9]*(_[a-z0-9]+)*$"
# A portable SQL subset. Provider-specific checks belong to the emitter.
RESERVED = frozenset("select from where join group order by table schema database null".split())


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    @field_validator("*", mode="after")
    @classmethod
    def reject_explicit_null(cls, value: object) -> object:
        if value is None:
            raise ValueError("omit optional fields instead of using null")
        return value


def sql_identifier(value: str) -> str:
    if value in RESERVED:
        raise ValueError("reserved SQL identifier")
    return value


def distinct(values: list[str]) -> list[str]:
    if len(set(values)) != len(values):
        raise ValueError("entries must be distinct")
    return values


Identifier = Annotated[str, Field(pattern=IDENTIFIER)]
SqlName = Annotated[
    Identifier,
    Field(json_schema_extra={"not": {"enum": sorted(RESERVED)}}),
    AfterValidator(sql_identifier),
]
Text = Annotated[str, Field(pattern=r"\S")]
Absent = SkipJsonSchema[None]
Names = Annotated[
    list[SqlName],
    Field(min_length=1, json_schema_extra={"uniqueItems": True}),
    AfterValidator(distinct),
]
Strings = Annotated[
    list[Text], Field(json_schema_extra={"uniqueItems": True}), AfterValidator(distinct)
]


def relative_path(value: str) -> str:
    for segment in value.split("/"):
        if segment in {".", ".."} or not re.fullmatch(r"[a-zA-Z0-9._-]+", segment):
            raise ValueError(
                "expected safe relative path segments using letters, digits, '.', '_' or '-'"
            )
    return value


def directory_prefix(value: str) -> str:
    if not value.endswith("/"):
        raise ValueError("directory prefix must end in '/'")
    relative_path(value[:-1])
    return value


def s3_uri(value: str) -> str:
    match = re.fullmatch(r"s3://([a-z0-9][a-z0-9.-]{1,61}[a-z0-9])/(.*)", value)
    if not match:
        raise ValueError("expected s3://bucket/ or s3://bucket/prefix/")
    bucket, prefix = match.groups()
    if ".." in bucket or re.fullmatch(r"[0-9]+(\.[0-9]+){3}", bucket):
        raise ValueError("invalid bucket name")
    if prefix:
        directory_prefix(prefix)
    return value


def cron(value: str) -> str:
    fields = value.split(" ")
    bounds = [(0, 59), (0, 23), (1, 31), (1, 12), (0, 7)]
    if len(fields) != len(bounds):
        raise ValueError("expected five numeric cron fields separated by spaces")
    for field, (low, high) in zip(fields, bounds, strict=True):
        for term in field.split(","):
            match = re.fullmatch(r"(\*|[0-9]{1,2})(?:-([0-9]{1,2}))?(?:/([0-9]{1,2}))?", term)
            if not match:
                raise ValueError(f"invalid cron term {term!r}")
            start, end, step = match.groups()
            if end and start == "*":
                raise ValueError(f"invalid cron range {term!r}")
            if step and (int(step) == 0 or (start != "*" and end is None)):
                raise ValueError(f"invalid cron step {term!r}")
            if start != "*" and not low <= int(start) <= int(end or start) <= high:
                raise ValueError(f"cron range must be ordered within {low}..{high}")
    return value


def validate_scale(precision: int, scale: int) -> None:
    if scale > precision:
        raise ValueError("scale must be less than or equal to precision")
