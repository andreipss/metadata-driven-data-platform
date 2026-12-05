"""Manifest v1 wire models. Tuples retain JSON array order and keep the IR immutable."""

from typing import Annotated, Literal, Self

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, model_validator

from metadata_platform.metadata.fields import (
    Identifier,
    SqlName,
    Text,
    cron,
    directory_prefix,
    relative_path,
    s3_uri,
    validate_scale,
)
from metadata_platform.metadata.identity import DestinationKey, product_identity


class FrozenModel(BaseModel):
    model_config = ConfigDict(frozen=True, strict=True, extra="forbid")


class ScalarField(FrozenModel):
    name: SqlName
    nullable: bool
    type: Literal["string", "timestamp"]


class DecimalField(FrozenModel):
    name: SqlName
    nullable: bool
    type: Literal["decimal"]
    precision: Annotated[int, Field(ge=1, le=38)]
    scale: Annotated[int, Field(ge=0, le=38)]

    @model_validator(mode="after")
    def check_scale(self) -> Self:
        validate_scale(self.precision, self.scale)
        return self


class FileIngestion(FrozenModel):
    mode: Literal["incremental"]
    strategy: Literal["file_based"]
    on_schema_change: Literal["fail"]


class Schedule(FrozenModel):
    schedule: Annotated[str, AfterValidator(cron)]
    timezone: Literal["UTC"]
    retries: Annotated[int, Field(ge=0)]
    retry_delay_seconds: Annotated[int, Field(ge=0)]


class FreshnessTarget(FrozenModel):
    column: SqlName
    max_age_minutes: Annotated[int, Field(gt=0)]


class Policy(FrozenModel):
    classification: Literal["internal"]
    retention_days: Annotated[int, Field(gt=0)] | None


class FileSource(FrozenModel):
    provider: Literal["filesystem"]
    prefix: Annotated[str, AfterValidator(directory_prefix)]
    format: Literal["parquet"]
    location_ref: Identifier


class BucketSource(FrozenModel):
    provider: Literal["s3"]
    prefix: Annotated[str, AfterValidator(s3_uri)]
    format: Literal["parquet"]
    location_ref: Identifier


class Relation(FrozenModel):
    schema_name: SqlName
    table: SqlName
    database_ref: Identifier


class DuckRelation(Relation):
    provider: Literal["duckdb"]
    database_path: Annotated[str, AfterValidator(relative_path)]


class SnowflakeRelation(Relation):
    provider: Literal["snowflake"]
    database_name: SqlName


Source = Annotated[FileSource | BucketSource, Field(discriminator="provider")]
Destination = Annotated[DuckRelation | SnowflakeRelation, Field(discriminator="provider")]
Column = Annotated[DecimalField | ScalarField, Field(discriminator="type")]
Key = Annotated[tuple[SqlName, ...], Field(min_length=1)]


def _distinct[T](items: tuple[T, ...], label: str) -> None:
    if len(set(items)) != len(items):
        raise ValueError(f"{label} must contain distinct entries")


def _ordered_set[T: (str, tuple[str, ...], tuple[str, tuple[str, ...]])](
    items: tuple[T, ...], label: str
) -> None:
    _distinct(items, label)
    if list(items) != sorted(items):
        raise ValueError(f"{label} must be sorted")


class ValueCheck(FrozenModel):
    column: SqlName
    values: Annotated[tuple[Text, ...], Field(min_length=1)]

    @model_validator(mode="after")
    def check_values(self) -> Self:
        _ordered_set(self.values, "accepted values")
        return self


class QualityRequirements(FrozenModel):
    not_null: tuple[SqlName, ...]
    unique: tuple[Key, ...]
    accepted_values: tuple[ValueCheck, ...]
    freshness: FreshnessTarget | None

    @model_validator(mode="after")
    def canonical_checks(self) -> Self:
        _ordered_set(self.not_null, "not_null")
        _ordered_set(self.unique, "unique")
        for key in self.unique:
            _distinct(key, "unique tuple")
        _ordered_set(tuple((c.column, c.values) for c in self.accepted_values), "accepted_values")
        return self


class CompiledProduct(FrozenModel):
    identity: str
    domain: Identifier
    name: Identifier
    owner: Identifier
    description: Text
    tags: tuple[Text, ...]
    source: Source
    destination: Destination
    columns: Annotated[tuple[Column, ...], Field(min_length=1)]
    primary_key: tuple[SqlName, ...]
    ingestion: FileIngestion
    orchestration: Schedule | None
    quality: QualityRequirements
    governance: Policy | None

    @model_validator(mode="after")
    def check_contract(self) -> Self:
        if self.identity != product_identity(self.domain, self.name):
            raise ValueError("identity must equal domain.name")
        _ordered_set(self.tags, "tags")
        _distinct(tuple(c.name for c in self.columns), "column names")
        _distinct(self.primary_key, "primary_key")
        columns = {c.name: c for c in self.columns}
        required = {c.name for c in self.columns if not c.nullable}
        if not set(self.primary_key) <= required:
            raise ValueError("primary_key must reference non-nullable columns")
        q = self.quality
        if not required <= set(q.not_null) <= columns.keys():
            raise ValueError("not_null must cover non-nullable columns and reference known names")
        if self.primary_key and self.primary_key not in q.unique:
            raise ValueError("unique must include the complete primary_key")
        if any(name not in columns for key in q.unique for name in key):
            raise ValueError("unique references an unknown column")
        if any(
            c.column not in columns or columns[c.column].type != "string" for c in q.accepted_values
        ):
            raise ValueError("accepted_values must reference string columns")
        if q.freshness and (
            q.freshness.column not in columns or columns[q.freshness.column].type != "timestamp"
        ):
            raise ValueError("freshness must reference a timestamp column")
        return self


class Manifest(FrozenModel):
    manifest_version: Literal["1"]
    metadata_api_version: Literal["mdp/v1alpha1"]
    environment: Identifier
    data_products: Annotated[tuple[CompiledProduct, ...], Field(min_length=1)]

    @model_validator(mode="after")
    def check_registry(self) -> Self:
        _ordered_set(tuple(p.identity for p in self.data_products), "product identities")
        owners: dict[DestinationKey, str] = {}
        for product in self.data_products:
            dest = product.destination
            database = dest.database_path if isinstance(dest, DuckRelation) else dest.database_name
            key = DestinationKey(dest.provider, database, dest.schema_name, dest.table)
            if key in owners:
                raise ValueError(
                    f"{self.environment}: {product.identity}.destination conflicts "
                    f"with {owners[key]}"
                )
            owners[key] = product.identity
        return self
