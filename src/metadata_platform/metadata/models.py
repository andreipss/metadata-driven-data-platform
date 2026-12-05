"""Structural and semantic contracts for mdp/v1alpha1 documents."""

from typing import Annotated, Literal, Self

from pydantic import AfterValidator, Field, ValidationError, field_validator, model_validator
from pydantic_core import PydanticCustomError

from .fields import (
    IDENTIFIER,
    Absent,
    Contract,
    Identifier,
    Names,
    SqlName,
    Strings,
    Text,
    cron,
    directory_prefix,
    relative_path,
    s3_uri,
    validate_scale,
)
from .identity import product_identity


class Named(Contract):
    name: Identifier


class ProductMetadata(Named):
    domain: Identifier
    owner: Identifier
    description: Text
    tags: Strings = Field(default_factory=list)


class Source(Contract):
    type: Literal["object_storage"]
    location_ref: Identifier
    prefix: Annotated[str, AfterValidator(directory_prefix)]
    format: Literal["parquet"]


class Destination(Contract):
    type: Literal["warehouse"]
    database_ref: Identifier
    schema_name: SqlName = Field(alias="schema")
    table: SqlName


class Ingestion(Contract):
    mode: Literal["incremental"]
    strategy: Literal["file_based"]
    on_schema_change: Literal["fail"]


class SimpleColumn(Contract):
    name: SqlName
    nullable: bool
    type: Literal["string", "timestamp"]


class DecimalColumn(Contract):
    name: SqlName
    nullable: bool
    type: Literal["decimal"]
    precision: Annotated[int, Field(ge=1, le=38)]
    scale: Annotated[int, Field(ge=0, le=38)]

    @model_validator(mode="after")
    def check_scale(self) -> Self:
        validate_scale(self.precision, self.scale)
        return self


Column = Annotated[SimpleColumn | DecimalColumn, Field(discriminator="type")]


def invalid_field(path: tuple[str | int, ...], message: str) -> ValidationError:
    return ValidationError.from_exception_data(
        "DataProduct",
        [
            {
                "type": PydanticCustomError("contract", "{detail}", {"detail": message}),
                "loc": path,
                "input": None,
            }
        ],
    )


class ProductSchema(Contract):
    columns: Annotated[list[Column], Field(min_length=1)]
    primary_key: Names | Absent = Field(default_factory=lambda: None)

    @field_validator("columns")
    @classmethod
    def unique_names(cls, columns: list[Column]) -> list[Column]:
        seen = set[str]()
        for index, column in enumerate(columns):
            if column.name in seen:
                raise invalid_field((index, "name"), f"duplicate column {column.name!r}")
            seen.add(column.name)
        return columns

    @model_validator(mode="after")
    def check_key(self) -> Self:
        columns = {col.name: col for col in self.columns}
        for index, name in enumerate(self.primary_key or []):
            if name not in columns or columns[name].nullable:
                raise invalid_field(
                    ("primary_key", index), f"{name!r} must name a declared non-nullable column"
                )
        return self


class Orchestration(Contract):
    schedule: Annotated[str, AfterValidator(cron)]
    timezone: Literal["UTC"]
    retries: Annotated[int, Field(ge=0)] = 0
    retry_delay_seconds: Annotated[int, Field(ge=0)] = 0


class Freshness(Contract):
    column: SqlName
    max_age_minutes: Annotated[int, Field(gt=0)]


class ColumnCheck(Contract):
    type: Literal["not_null", "unique"]
    columns: Names


class AcceptedValues(Contract):
    type: Literal["accepted_values"]
    column: SqlName
    values: Annotated[Strings, Field(min_length=1)]


class Quality(Contract):
    freshness: Freshness | Absent = Field(default_factory=lambda: None)
    checks: list[Annotated[ColumnCheck | AcceptedValues, Field(discriminator="type")]] = Field(
        default_factory=list
    )


class Governance(Contract):
    classification: Literal["internal"]
    retention_days: Annotated[int, Field(gt=0)] | Absent = Field(default_factory=lambda: None)


class ProductSpec(Contract):
    source: Source
    destination: Destination
    ingestion: Ingestion
    product_schema: ProductSchema = Field(alias="schema")
    orchestration: Orchestration | Absent = Field(default_factory=lambda: None)
    quality: Quality | Absent = Field(default_factory=lambda: None)
    governance: Governance | Absent = Field(default_factory=lambda: None)

    @model_validator(mode="after")
    def quality_columns(self) -> Self:
        if self.quality is None:
            return self
        types = {c.name: c.type for c in self.product_schema.columns}
        freshness = self.quality.freshness
        if freshness and types.get(freshness.column) != "timestamp":
            raise invalid_field(
                ("quality", "freshness", "column"),
                f"{freshness.column!r} must name a timestamp column",
            )
        for i, check in enumerate(self.quality.checks):
            if isinstance(check, AcceptedValues):
                if types.get(check.column) != "string":
                    raise invalid_field(
                        ("quality", "checks", i, "column"),
                        f"{check.column!r} must name a string column",
                    )
            else:
                for j, name in enumerate(check.columns):
                    if name not in types:
                        raise invalid_field(
                            ("quality", "checks", i, "columns", j), f"unknown column {name!r}"
                        )
        return self


class DataProduct(Contract):
    api_version: Literal["mdp/v1alpha1"]
    kind: Literal["DataProduct"]
    metadata: ProductMetadata
    spec: ProductSpec

    @property
    def identity(self) -> str:
        return product_identity(self.metadata.domain, self.metadata.name)


class Filesystem(Contract):
    type: Literal["filesystem"]
    path: Annotated[str, AfterValidator(relative_path)]


class S3(Contract):
    type: Literal["s3"]
    uri: Annotated[str, AfterValidator(s3_uri)]


class DuckDB(Contract):
    type: Literal["duckdb"]
    path: Annotated[str, AfterValidator(relative_path)]


class Snowflake(Contract):
    type: Literal["snowflake"]
    database: SqlName


Location = Annotated[Filesystem | S3, Field(discriminator="type")]
Database = Annotated[DuckDB | Snowflake, Field(discriminator="type")]


class EnvironmentSpec(Contract):
    locations: dict[Identifier, Location] = Field(
        json_schema_extra={"propertyNames": {"pattern": IDENTIFIER}}
    )
    databases: dict[Identifier, Database] = Field(
        json_schema_extra={"propertyNames": {"pattern": IDENTIFIER}}
    )


class Environment(Contract):
    api_version: Literal["mdp/v1alpha1"]
    kind: Literal["Environment"]
    metadata: Named
    spec: EnvironmentSpec
