# Draft metadata contract · mdp/v1alpha1

This document proposes the input contract for Phase 1. Phase 0 ships YAML examples only. All parsing, validation, resolution, schema export, compilation and execution described below are planned.

## Documents and identity

Each UTF-8 YAML file holds one mapping. Require `api_version`, `kind`, `metadata` and `spec`. Dispatch on the exact pair `mdp/v1alpha1` and `DataProduct` or `Environment`. Reject unsupported versions and kinds, unknown properties at every depth, duplicate mapping keys, merge keys, aliases, custom tags and multiple documents. Use PyYAML safe construction and strict Pydantic v2 types. Check duplicate keys before mapping construction discards them. Reject null for all fields below. Optional fields can be omitted.

Product identity is the pair `(domain, name)`, displayed as `domain.name`. Registry paths follow `configs/data_products/<domain>/<name>.yaml`. Check the declared identity against the path and index all identities before emission. Any repeat, including identical content in a second file, fails the registry. A rename changes identity and requires an explicit migration review. In one environment, two products resolving to the same physical table also conflict.

Use unquoted lower snake case for product, domain, owner, reference, environment, database, schema, table and column identifiers. The draft grammar is `[a-z][a-z0-9]*(?:_[a-z0-9]+)*`. Reject expressions and dotted components. The cloud adapter must additionally validate backend-specific lengths and reserved words before emission.

## DataProduct fields

Paths below are relative to the product root. Fields are required unless the table specifies an omission rule. Integers exclude booleans. Strings with content must be nonblank.

| Path | Draft shape and semantics |
| --- | --- |
| `metadata` | Require `name`, `domain`, `owner` and text `description`. Optional `tags` defaults to an empty list of distinct nonblank strings. |
| `spec.source` | Require `type: object_storage`, `format: parquet`, a `location_ref` and a relative directory `prefix` ending in a slash. |
| `spec.destination` | Require `type: warehouse`, `database_ref`, `schema` and `table`. |
| `spec.ingestion` | Require `mode: incremental`, `strategy: file_based` and `on_schema_change: fail`. The combination is reserved for immutable files. A change to an already processed object needs reconciliation. |
| `spec.schema.columns` | Ordered nonempty list of unique column names. Each entry requires `name`, `type` and explicit boolean `nullable`. |
| `spec.schema.primary_key` | Optional. Omission means no logical key. When supplied, require a nonempty ordered list of distinct declared, non-nullable columns. |
| `spec.orchestration` | Optional. Omission requests manual execution. When present require five-field cron `schedule` and `timezone` (initial enumeration: `UTC`). `retries` and `retry_delay_seconds` default to 0 and accept nonnegative integers. |
| `spec.quality` | Optional. `checks` defaults to an empty list. Optional `freshness` requires a declared timestamp `column` and positive integer `max_age_minutes`. Compare the latest event timestamp with the execution clock in UTC. |
| `spec.governance` | Optional. If present require `classification` (initial enumeration: `internal`). Optional `retention_days` is a positive integer. Omission expresses no retention target. |

Logical types for the first contract are `string` (text), `timestamp` (UTC instant) and `decimal` (exact fixed point). Decimal requires integer `precision` from 1 through 38 and integer `scale` from 0 through precision. Both properties are forbidden on other types. Adapter-specific timestamp precision and conversions need conformance tests before ingestion.

## Quality and physical enforcement

- A `not_null` check requires a nonempty, distinct list of declared `columns`. Each column yields a separate test. A non-nullable declaration also requests a generated not-null test.
- A `unique` check uses the complete tuple of its nonempty, distinct `columns`. A logical primary key requests the same tuple test and non-null tests on all its members. Emit each equivalent test once. Composite keys must preserve tuple semantics.
- `accepted_values` requires one declared string `column` and a nonempty list of distinct string `values`. Nullability is evaluated separately.
- Phase 1 checks declarations and references. Phase 4 owns test generation and execution. Emitters must report any unsupported capability. A primary key on a standard Snowflake table is informational. Uniqueness requires an executed check. Physical nullability DDL and constraint behavior are adapter responsibilities. [Snowflake constraints](https://docs.snowflake.com/en/sql-reference/constraints-overview)
- Classification and retention express desired policy. Phase 0 implements no access grants, retention jobs, masking or data deletion. Policy enforcement needs an owner and verification before it can be reported as active.

## Environment selection and paths

An Environment requires `metadata.name` and maps `spec.locations` and `spec.databases` keyed by reference identifier. A filesystem location has `type: filesystem` and `path`. An S3 location has `type: s3` and `uri`. A DuckDB database has `type: duckdb` and `path`. A Snowflake database has `type: snowflake` and `database`. Require exactly the fields for the selected type. Cloud examples use illustrative names.

Apply contract defaults, read explicit product properties, then bind references from the single selected environment. An environment can replace only physical bindings. There is no overlay across environments or implicit shell interpolation. Missing references, wrong binding types, duplicate bindings and file/name disagreement fail. A structural-only registry check can run without an environment. A request to resolve bindings must name one.

Local paths are repository-relative POSIX paths. Prefixes and local paths reject absolute forms, empty interior segments, backslashes, traversal and dot segments. Keep a trailing slash only for directory prefixes. Restrict S3 URIs to bucket and key prefix without credentials, query or fragment. At runtime, check containment after filesystem resolution, including symlinks. Examples bind the same `ecommerce.orders` product to local `data/landing/orders/` or the dev S3 prefix ending in `ecommerce/orders/`.

## Versioning and implementation gates

The API version evolves independently of the Python distribution. Alpha permits reviewed breaking changes accompanied by a changelog entry, examples and migration guidance. Once stable, a version must continue to accept previously valid documents with the same meaning. Add optional properties with compatible defaults or introduce a new API version. Reject future versions explicitly. Export and review JSON Schema per kind and version in Phase 1. Semantic constraints spanning files or fields also require executable validation.

The Phase 1 review should settle cron grammar, reserved identifiers and timestamp precision. Later phases add each execution capability only after it has a concrete adapter and acceptance tests.
