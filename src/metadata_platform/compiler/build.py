"""Pure transformation from a resolved registry to the manifest v1 representation."""

from metadata_platform.metadata.models import AcceptedValues, DataProduct, DecimalColumn, DuckDB
from metadata_platform.metadata.registry import ResolvedProduct, ResolvedRegistry

from .models import (
    BucketSource,
    CompiledProduct,
    DecimalField,
    Destination,
    DuckRelation,
    FileIngestion,
    FileSource,
    FreshnessTarget,
    Manifest,
    Policy,
    QualityRequirements,
    ScalarField,
    Schedule,
    SnowflakeRelation,
    Source,
    ValueCheck,
)


def _quality(product: DataProduct) -> QualityRequirements:
    spec = product.spec
    schema = spec.product_schema
    not_null = {col.name for col in schema.columns if not col.nullable}
    unique = {tuple(schema.primary_key)} if schema.primary_key else set()
    allowed: set[tuple[str, tuple[str, ...]]] = set()
    quality = spec.quality
    if quality:
        for check in quality.checks:
            if isinstance(check, AcceptedValues):
                allowed.add((check.column, tuple(sorted(check.values))))
            elif check.type == "unique":
                unique.add(tuple(check.columns))
            else:
                not_null.update(check.columns)
    return QualityRequirements(
        not_null=tuple(sorted(not_null)),
        unique=tuple(sorted(unique)),
        accepted_values=tuple(ValueCheck(column=c, values=v) for c, v in sorted(allowed)),
        freshness=FreshnessTarget.model_validate(quality.freshness, from_attributes=True)
        if quality and quality.freshness
        else None,
    )


def _compile_product(entry: ResolvedProduct) -> CompiledProduct:
    product, binding = entry.product, entry.bindings
    metadata, spec = product.metadata, product.spec
    source_model = FileSource if binding.source_type == "filesystem" else BucketSource
    source: Source = source_model.model_validate(
        {
            "provider": binding.source_type,
            "prefix": binding.source_prefix,
            "format": spec.source.format,
            "location_ref": spec.source.location_ref,
        }
    )
    dest = spec.destination
    db = binding.database
    destination: Destination
    if isinstance(db, DuckDB):
        destination = DuckRelation(
            provider=db.type,
            database_path=db.path,
            database_ref=dest.database_ref,
            schema_name=dest.schema_name,
            table=dest.table,
        )
    else:
        destination = SnowflakeRelation(
            provider=db.type,
            database_name=db.database,
            database_ref=dest.database_ref,
            schema_name=dest.schema_name,
            table=dest.table,
        )
    return CompiledProduct(
        identity=product.identity,
        domain=metadata.domain,
        name=metadata.name,
        owner=metadata.owner,
        description=metadata.description,
        tags=tuple(sorted(metadata.tags)),
        source=source,
        destination=destination,
        columns=tuple(
            DecimalField.model_validate(c, from_attributes=True)
            if isinstance(c, DecimalColumn)
            else ScalarField.model_validate(c, from_attributes=True)
            for c in spec.product_schema.columns
        ),
        primary_key=tuple(spec.product_schema.primary_key or ()),
        ingestion=FileIngestion.model_validate(spec.ingestion, from_attributes=True),
        orchestration=Schedule.model_validate(spec.orchestration, from_attributes=True)
        if spec.orchestration
        else None,
        governance=Policy.model_validate(spec.governance, from_attributes=True)
        if spec.governance
        else None,
        quality=_quality(product),
    )


def compile_manifest(registry: ResolvedRegistry) -> Manifest:
    """Compile the whole environment or raise a validation error before publication."""
    products = tuple(
        _compile_product(p) for p in sorted(registry.products, key=lambda p: p.product.identity)
    )
    return Manifest(
        manifest_version="1",
        metadata_api_version=registry.metadata_api_version,
        environment=registry.environment,
        data_products=products,
    )
