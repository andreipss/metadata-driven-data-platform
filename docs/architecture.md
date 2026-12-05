# Architecture

The implemented control plane loads the registry, validates the v1alpha1 contracts, resolves one environment and compiles a typed snapshot. The CLI writes manifest v1, inspects products and describes desired actions offline. Dashed edges from the compiled manifest lead to future consumers. Each arrow represents an intended dependency or artifact handoff.

```mermaid
flowchart TD
    USER[Data Product Owner]
    CONFIG[Version-controlled YAML Metadata Registry]

    USER --> CONFIG

    subgraph CP[Control Plane]
        LOADER[Configuration Loader]
        VALIDATOR[Schema and Semantic Validation]
        RESOLVER[Environment Resolver]
        COMPILER[Metadata Compiler]
        IR[Normalized Intermediate Representation]

        LOADER --> VALIDATOR
        VALIDATOR --> RESOLVER
        RESOLVER --> COMPILER
        COMPILER --> IR
    end

    CONFIG --> LOADER

    IR --> MANIFEST[Canonical environment manifest]
    IR --> LOGICAL[Logical plan]
    IR --> INSPECT[Product inspection]
    MANIFEST -.-> INGEST[Future ingestion adapters]
    MANIFEST -.-> TF[Terraform Input Generator]
    MANIFEST -.-> DAG[Dagster Asset Factory]
    MANIFEST -.-> DBT[dbt Metadata Generator]

    CONFIG --> CI[GitHub Actions]
    CI --> LOADER
    TF --> PLAN[Terraform Plan]
    CI --> PLAN
    PLAN --> APPROVAL[Manual Deployment Approval]
    APPROVAL --> APPLY[Terraform Apply]

    subgraph LOCAL[Local Data Plane]
        FILES[Local Parquet Files]
        DUCK[DuckDB Bronze]
        LS[dbt Silver]
        LG[dbt Gold]

        FILES --> DUCK
        DUCK --> LS
        LS --> LG
    end

    subgraph CLOUD[Cloud Data Plane]
        S3[AWS S3 Landing]
        STAGE[Snowflake External Stage]
        BRONZE[Snowflake Bronze]
        SILVER[dbt Silver]
        GOLD[dbt Gold]

        S3 --> STAGE
        STAGE --> BRONZE
        BRONZE --> SILVER
        SILVER --> GOLD
    end

    APPLY -. Infrastructure Provisioning .-> CLOUD
    DAG -. Orchestration .-> LOCAL
    DAG -. Orchestration .-> CLOUD
    DBT -. Sources and Tests .-> LS
    DBT -. Sources and Tests .-> SILVER

    LOCAL -. Execution Metadata .-> OBS
    CLOUD -. Execution Metadata .-> OBS

    OBS[Observability, Audit, Data Quality and Lineage]
```

## Boundaries and ownership

| Owner | Inputs | Responsibility |
| --- | --- | --- |
| Registry and control plane | Versioned product files plus one environment | Validate structure and references, reject conflicts, resolve logical names and compile a typed intermediate representation (IR). |
| Emitters | Versioned IR | Produce stable input maps for Terraform, orchestration definitions and dbt sources/tests. Sort unordered maps and product IDs. Preserve column and composite-key order. Keep timestamps, host paths and runtime state outside artifacts. |
| GitHub Actions and Terraform | Reviewed change and compiled maps | CI validates and plans. An authorized deployment applies the reviewed infrastructure plan. Shared platform resources have a single owner. Per-product resources use stable map keys. |
| Dagster and ingestion adapters | Compiled asset specifications and runtime credentials | Schedule and materialize data. Audit attempts, reconcile committed inputs and handle replay. The orchestrator has no Terraform lifecycle permissions. |
| dbt and product authors | Generated source declarations, tests and handwritten SQL | Materialize Silver and Gold. Product authors own business SQL and review every transformation change. |
| Data plane | Immutable landing objects and committed Bronze data | Store data and record runtime facts including materializations, failures and data quality results. |

## Reading the diagram

The CLI's `mdp plan` explains product intent using compiled metadata. Terraform separately compares configuration with provider state. Its plan can require credentials and can contain sensitive data. CI runs the Python checks, verifies schema drift and the example registries, and builds the Python distribution.

Local file locations and warehouse bindings belong to the selected environment. The compiler retains portable relative paths. An adapter resolves them against an explicit root at execution time. Phase 3 will exercise file ingestion and SQL locally with DuckDB. Snowflake stage permissions, timestamp behavior, quoted identifiers, decimal casts and COPY history need independent cloud tests.

The dbt arrows indicate consumers of generated metadata. A generated dbt source identifies a Bronze relation, so a source test can fail before Silver is materialized.

Schema validation can reject an unknown column reference offline. Detecting duplicate *rows* needs execution against data. File identity stops file replay from re-appending rows, while a logical primary key describes row identity across files. The audit transaction, reconciliation strategy, concurrent writers and retention policy require separate decisions before reliability guarantees.

## Repository growth by milestone

| Phase | Intended location and purpose |
| --- | --- |
| 1 | `src/metadata_platform/metadata/` for parsing, models and resolution. `schemas/` for exported contracts. `tests/fixtures/` for positive and negative registry cases. |
| 2 | `compiler/` within the package owns IR construction, manifest I/O and logical planning. Generated manifests default to `artifacts/`. Provider emitters arrive with their consumers. |
| 3 | Package `adapters/` for the first concrete ports, `examples/ecommerce/` for synthetic data, `tests/integration/` and `tests/e2e/` for ingestion and recovery. |
| 4–5 | `transformations/dbt/` for handwritten models and generated metadata boundaries. `orchestration/dagster/` for assets and environment resources. |
| 6–7 | `infrastructure/bootstrap/`, `environments/` and `modules/{aws,snowflake}/` under the infrastructure root for state bootstrap, roots and reusable modules. Document state ownership, IAM, KMS and teardown before deployment. |
| 8–9 | Introduce package observability components and operational runbooks alongside the behavior they describe. Add shared core utilities only when multiple callers need them. |

The initial [decision records](decisions/) distinguish accepted architecture from choices awaiting evidence.
