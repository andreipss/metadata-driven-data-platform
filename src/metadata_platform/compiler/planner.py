"""Describe desired capabilities from the IR without opening a data source."""

from typing import Annotated, Literal

from pydantic import Field

from .models import (
    Destination,
    DuckRelation,
    FileIngestion,
    FrozenModel,
    Manifest,
    Policy,
    QualityRequirements,
    Schedule,
    Source,
)


class SourceBinding(FrozenModel):
    kind: Literal["source_binding"] = "source_binding"
    status: Literal["resolved"] = "resolved"
    source: Source


class FutureAction(FrozenModel):
    status: Literal["deferred"] = "deferred"


class PrepareDestination(FutureAction):
    kind: Literal["prepare_destination"] = "prepare_destination"
    destination: Destination


class IngestFiles(FutureAction):
    kind: Literal["ingest_files"] = "ingest_files"
    ingestion: FileIngestion


class ScheduleRuns(FutureAction):
    kind: Literal["schedule_runs"] = "schedule_runs"
    orchestration: Schedule


class CheckQuality(FutureAction):
    kind: Literal["check_quality"] = "check_quality"
    quality: QualityRequirements


class ApplyGovernance(FutureAction):
    kind: Literal["apply_governance"] = "apply_governance"
    governance: Policy


type Action = Annotated[
    SourceBinding
    | PrepareDestination
    | IngestFiles
    | ScheduleRuns
    | CheckQuality
    | ApplyGovernance,
    Field(discriminator="kind"),
]


class ProductPlan(FrozenModel):
    identity: str
    actions: tuple[Action, ...]


class LogicalPlan(FrozenModel):
    plan_version: Literal["1"] = "1"
    environment: str
    products: tuple[ProductPlan, ...]


def plan(manifest: Manifest) -> LogicalPlan:
    products = []
    for p in manifest.data_products:
        actions: list[Action] = [
            SourceBinding(source=p.source),
            PrepareDestination(destination=p.destination),
            IngestFiles(ingestion=p.ingestion),
        ]
        if p.orchestration:
            actions.append(ScheduleRuns(orchestration=p.orchestration))
        q = p.quality
        if q.not_null or q.unique or q.accepted_values or q.freshness:
            actions.append(CheckQuality(quality=q))
        if p.governance:
            actions.append(ApplyGovernance(governance=p.governance))
        products.append(ProductPlan(identity=p.identity, actions=tuple(actions)))
    return LogicalPlan(environment=manifest.environment, products=tuple(products))


def _summary(action: Action) -> str:
    if isinstance(action, SourceBinding):
        return f"Source binding: {action.source.format} at {action.source.prefix}"
    if isinstance(action, PrepareDestination):
        dest = action.destination
        database = dest.database_path if isinstance(dest, DuckRelation) else dest.database_name
        return f"Prepare {dest.provider} relation {database} / {dest.schema_name}.{dest.table}"
    if isinstance(action, IngestFiles):
        return f"Configure {action.ingestion.mode} {action.ingestion.strategy} ingestion"
    if isinstance(action, ScheduleRuns):
        return f"Schedule runs at {action.orchestration.schedule} ({action.orchestration.timezone})"
    if isinstance(action, CheckQuality):
        return "Evaluate declared and schema-derived quality requirements"
    return f"Apply {action.governance.classification} governance policy"


def render_plan(logical_plan: LogicalPlan) -> str:
    lines = [f"Logical plan for {logical_plan.environment} (desired state only)"]
    for product in logical_plan.products:
        lines.append(product.identity)
        for action in product.actions:
            lines.append(f"  [{action.status}] {_summary(action)}")
    return "\n".join(lines)
