# Implementation roadmap

Each row sequence within a phase is an independently reviewable change. Promote capabilities to implemented only when the exit evidence is recorded in the [handoff](project-status.md).

## 0 · Repository foundation (implemented)

1. Package the CLI and exercise its public help, version and error contracts.
2. Lock the development environment, run the quality suite and build the distribution in CI.
3. Review the draft registry, ownership boundaries, ADRs and contribution workflow.

Exit evidence: installation, CLI smoke tests, pytest, Ruff lint and format, and mypy. Record local verification separately from hosted CI.

## 1 · Metadata specification and validation (implemented)

1. Define strict Pydantic v2 product and environment models. Add safe single-document YAML loading, duplicate-key diagnostics, and negative fixtures.
2. Check references, identifier/path safety, type parameters, key/column relationships, registry collisions and environment selection offline.
3. Export versioned JSON Schemas. Deliver `mdp validate` with file and field diagnostics and schema drift tests.

Exit evidence: examples pass, invalid and ambiguous registries fail, hostile YAML is rejected and tests require no network or credentials.

## 2 · Metadata compiler (implemented)

1. Specify typed IR, product IDs, identifier normalization and collision handling.
2. Emit a versioned manifest with portable paths and canonical ordering. Define generated directory ownership, stale output handling and atomic writes.
3. Add compile, logical plan and inspect commands. Compare golden outputs across environment selections, registry order and checkout roots.

Local and dev golden manifests, cross-checkout byte comparisons, compiler and CLI tests verify the Phase 2 exit criteria. Run `make check` to reproduce them. [Manifest contract](compiled-manifest.md)

## 3 · Local ingestion vertical slice

1. Generate deterministic synthetic order batches as Parquet. Implement the necessary file source and DuckDB warehouse boundaries.
2. Establish immutable file identity and an audit/checkpoint transaction with the Bronze write. Specify writer concurrency, row duplicates across distinct files and changed content at an existing path.
3. Test retries, explicit replay and failures before and after commit.

Exit evidence: one product ingests from a fresh checkout. A repeated file adds zero rows, a new file advances the checkpoint, and a crash/retry preserves the documented guarantees.

## 4 · dbt transformations and quality

1. Add dbt Core and dbt-duckdb to the local integration environment. Generate sources, declared tests and freshness settings into owned paths.
2. Implement reviewed Silver and Gold SQL, including deterministic row handling where required.
3. Define failure thresholds and preserve dbt run, test and freshness artifacts.

Exit evidence: clean data materializes Bronze through Gold. Inject null, duplicate-key, stale and invalid currency cases and assert the corresponding failures.

## 5 · Dagster orchestration

1. Materialize local ingestion assets from the IR and supply environment resources.
2. Integrate dbt assets using dagster-dbt, record materialization metadata and expose dependencies.
3. Add schedules, retries and a second product. Introduce partitions and bounded backfills when the workload establishes a partition key.

Exit evidence: both products use the same factory. An orchestrated run exposes dependencies, a retry and quality results. Phases 0–5 constitute the local MVP.

## 6 · Terraform and cloud infrastructure

1. Decide bootstrap ownership, environment/account boundaries, protected state, approval roles and teardown responsibility in an ADR.
2. Select compatible official AWS and Snowflake provider versions and commit provider locks. Build reusable modules for S3, IAM, KMS where appropriate, storage integrations, schemas, roles and warehouses.
3. Generate stable per-product input maps. Validate formatting and configuration, review plans and document warehouse auto-suspend and resource cleanup.

Exit evidence: identical inputs yield identical maps. An authorized reviewer can inspect a plan and understand its cost and ownership. Production apply requires explicit approval.

## 7 · AWS and Snowflake ingestion

1. Bind the existing product to S3 and Snowflake. Establish short-lived AWS access, supported non-interactive Snowflake authentication and scoped storage integration permissions.
2. Implement external-stage COPY ingestion, durable batch audit and reconciliation across storage and warehouse failure boundaries.
3. Exercise real cloud permissions, COPY behavior, type mappings, partial failures and historical replay beyond warehouse load-history retention.

Exit evidence: documented cloud tests demonstrate retry and duplicate prevention on authorized infrastructure. Phases 0–7 constitute the first cloud-enabled release.

## 8 · Reliability and observability

1. Capture structured execution metrics, freshness, lineage and data quality outcomes with stable product and run identifiers.
2. Specify schema compatibility and verify safe additive changes against both providers.
3. Add alert routing, operational runbooks, failure injection and repeatable benchmarks.

Exit evidence: operators can trace a failure, detect incompatible schemas and recover from an interrupted run. Publish measured throughput alongside data size, environment and methodology.

## 9 · Open-source release

1. Reproduce the local quick start from a clean checkout. Publish example products, sequence diagrams and a demonstration scenario.
2. Review dependencies, security, licensing, data provenance and release/version procedures.
3. Record benchmark evidence, run CI and prepare the first public release under separate authorization.

Exit evidence: a new contributor can reproduce the documented demo. Release notes match implemented capabilities and the distribution contains only authorized code and data.

## Outside the MVP

Streaming, CDC, Kafka, Kubernetes, Iceberg, multi-cloud, web administration, AI incident investigation, automatic remediation, enterprise multi-tenancy and a central metadata database require separate proposals.
