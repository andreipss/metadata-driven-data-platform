# Metadata contract · mdp/v1alpha1

The Phase 1 reader implements `mdp/v1alpha1`. Run `mdp validate` for product and registry checks, or `mdp validate --env local` to resolve the selected physical bindings. Both run offline. The generated JSON Schemas describe document structure for editors and other consumers. The CLI also checks cross-field rules, safe paths and registry-wide conflicts. [DataProduct schema](../schemas/mdp/v1alpha1/data-product.schema.json) · [Environment schema](../schemas/mdp/v1alpha1/environment.schema.json)

## Documents and identity

Each UTF-8 YAML file holds one mapping. Require `api_version`, `kind`, `metadata` and `spec`. Dispatch on the exact pair `mdp/v1alpha1` and `DataProduct` or `Environment`. Reject unsupported versions and kinds, unknown properties at every depth, duplicate mapping keys, merge keys, aliases, custom tags and multiple documents. Use PyYAML safe construction and strict Pydantic v2 types. Check duplicate keys before mapping construction discards them. Documents are limited to 1 MiB and 64 nested collections. The reader accepts mappings with string keys, sequences, and safe string, boolean, integer, float and null scalars. The models subsequently enforce field types. Quote text that PyYAML would interpret as a boolean or number. Reject null for all fields below. Optional fields can be omitted.

Product identity is the pair `(domain, name)`, displayed as `domain.name`. Registry paths follow `configs/data_products/<domain>/<name>.yaml` (the `.yml` suffix is also accepted). Check the declared identity against the path and index all identities before emission. Any repeat, including identical content in a second file, fails the registry. A rename changes identity and requires an explicit migration review. In one environment, two products resolving to the same physical table also conflict.

Use unquoted lower snake case for product, domain, owner, reference, environment, database, schema, table and column identifiers. The identifier grammar is `[a-z][a-z0-9]*(?:_[a-z0-9]+)*`. Reject expressions and dotted components. For SQL database, schema, table and column names, the portable reserved set is `select`, `from`, `where`, `join`, `group`, `order`, `by`, `table`, `schema`, `database` and `null`. Provider-specific lengths and additional reserved words belong to future emitters.

## DataProduct fields

Paths below are relative to the product root. Fields are required unless the table specifies an omission rule. Integers exclude booleans. Strings with content must be nonblank.

| Path | Shape and semantics |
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

Logical types for the first contract are `string` (text), `timestamp` (UTC instant) and `decimal` (exact fixed point). Decimal requires integer `precision` from 1 through 38 and integer `scale` from 0 through precision. Both properties are forbidden on other types. The logical timestamp is a UTC instant at microsecond precision. Phase 1 validates its declaration. Precision loss and adapter conversions require data-plane conformance tests before ingestion.

Schedules have five space-separated fields for minute (0–59), hour (0–23), day of month (1–31), month (1–12), and day of week (0–7, Sunday at either endpoint). Each field accepts a wildcard, numeric value, ascending inclusive range, or comma-separated list. Wildcards and ranges accept a positive one- or two-digit step. Macros and named months/weekdays are outside this version. Phase 1 validates schedule syntax. Dagster will own execution.

## Quality and physical enforcement

- A `not_null` check requires a nonempty, distinct list of declared `columns`. Each column yields a separate test. A non-nullable declaration also requests a generated not-null test.
- A `unique` check uses the complete tuple of its nonempty, distinct `columns`. A logical primary key requests the same tuple test and non-null tests on all its members. Emit each equivalent test once. Composite keys must preserve tuple semantics.
- `accepted_values` requires one declared string `column` and a nonempty list of distinct string `values`. Nullability is evaluated separately.
- Phase 1 checks declarations and references. Phase 4 owns test generation and execution. Emitters must report any unsupported capability. A primary key on a standard Snowflake table is informational. Uniqueness requires an executed check. Physical nullability DDL and constraint behavior are adapter responsibilities. [Snowflake constraints](https://docs.snowflake.com/en/sql-reference/constraints-overview)
- Classification and retention express desired policy. Validation records these declarations. Access grants, retention jobs, masking and data deletion require later implementations. Policy enforcement needs an owner and verification before it can be reported as active.

## Environment selection and paths

An Environment requires `metadata.name` and maps `spec.locations` and `spec.databases` keyed by reference identifier. A filesystem location has `type: filesystem` and `path`. An S3 location has `type: s3` and `uri`. A DuckDB database has `type: duckdb` and `path`. A Snowflake database has `type: snowflake` and `database`. Require exactly the fields for the selected type. Cloud examples use illustrative names.

The CLI reads `<registry parent>/environments/<env>.yaml` only when selected. The filename stem must equal the declared environment name. Product registry symlinks and symlinked environment files/directories are rejected. An empty product registry fails validation.

Apply contract defaults, read explicit product properties, then bind references from the single selected environment. An environment can replace only physical bindings. There is no overlay across environments or implicit shell interpolation. Missing references, wrong binding types, duplicate bindings and file/name disagreement fail. Product and cross-field validation can run without an environment. A request to resolve bindings must name one.

Local paths are repository-relative POSIX paths. Each segment uses ASCII letters, digits, dot, underscore and hyphen. Comparison uses the declared portable path, with case preserved. Prefixes and local paths reject absolute forms, empty interior segments, backslashes, traversal and dot segments. Keep a trailing slash only for directory prefixes. Use `s3://bucket/` or `s3://bucket/prefix/` with the same safe prefix segments and a lowercase bucket name. Credentials, query and fragment components are rejected. At runtime, check containment after filesystem resolution, including symlinks. Examples bind the same `ecommerce.orders` product to local `data/landing/orders/` or the dev S3 prefix ending in `ecommerce/orders/`.

## Versioning and implementation gates

The API version evolves independently of the Python distribution. Alpha permits reviewed breaking changes accompanied by a changelog entry, examples and migration guidance. Once stable, a version must continue to accept previously valid documents with the same meaning. Add optional properties with compatible defaults or introduce a new API version. Reject future versions explicitly. Regenerate both checked-in schemas with `make schemas`. Review schema diffs alongside model changes. Semantic constraints spanning files or fields also require executable validation.

## Handoff to the compiler

Phase 2 consumes the validated product and its selected environment bindings. It carries reference names alongside portable resolved locations, preserves column and composite-key order, and combines declared and schema-derived tests into effective quality requirements. Downstream consumers read the versioned artifact. The authored API remains `mdp/v1alpha1`. [Compiled manifest v1](compiled-manifest.md)
