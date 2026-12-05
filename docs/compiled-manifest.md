# Compiled manifest v1

A manifest describes all products in one selected environment. Consumers can use this file as their only metadata input. The Python reader validates both its shape and its semantic invariants offline. The JSON Schema describes the structural subset for other languages and editors. The two example artifacts are complete, byte-exact compiler outputs. [JSON Schema](../schemas/manifest/v1/manifest.schema.json) · [Local example](../tests/fixtures/compiled/manifest.local.json) · [Dev example](../tests/fixtures/compiled/manifest.dev.json)

## Read the artifact

```python
from pathlib import Path

from metadata_platform.compiler.artifacts import read_manifest

manifest = read_manifest(Path("artifacts/manifest.local.json"))
for product in manifest.data_products:
    print(product.identity, product.source.prefix, product.destination.table)
```

The reader accepts UTF-8 JSON with arbitrary object key order and insignificant whitespace. It requires the canonical array ordering described below. Invalid versions, unknown properties, duplicate JSON object keys, unsafe paths, inconsistent column references and conflicting destinations raise `MetadataError`. The compiler returns the same frozen Pydantic types with tuple collections from `compile_manifest(resolve_registry(registry_path, env))`.

## Contract and identity

| Field | Meaning in v1 |
| --- | --- |
| `manifest_version`, `metadata_api_version`, `environment` | Required strings. Version `1` compiles `mdp/v1alpha1` for exactly one named environment. |
| `data_products` | Nonempty array in ascending `domain.name` order. Each identity must be unique and agree with the separate domain and name fields. |
| `owner`, `description`, `tags` | Authored ownership and text. Tags form a sorted set. The canonical identity also serves as the display label. |
| `source` | Provider (`filesystem` or `s3`), format (`parquet`), original `location_ref` and the complete resolved directory `prefix`, including its final slash. |
| `destination` | Provider, original `database_ref`, `schema_name` and `table`. DuckDB carries `database_path`. Snowflake carries `database_name`. |
| `columns`, `primary_key` | Ordered logical schema with explicit nullability. Decimal carries integer precision and scale. Timestamp denotes a UTC instant at microsecond precision. An empty key denotes no declared key. |
| `ingestion` | Immutable-file incremental intent, file-based strategy and fail-on-schema-change behavior for a future adapter. |
| `orchestration` | UTC cron, retries and retry delay with defaults applied. Null denotes manual execution. |
| `quality` | Effective checks with typed column references. `not_null` combines non-nullable columns and declared checks. `unique` combines declared tuples and the complete logical primary key. Identical tests occur once. Each accepted-values check retains its column and distinct permitted strings. Each differently constrained check remains independent. Freshness retains its timestamp column and maximum age in minutes, or null. |
| `governance` | Classification and optional retention target. A null policy or retention target expresses absence. |

The logical product key spans environments. An environment-specific product key is the pair of environment and identity. Physical destination ownership within an environment uses the tuple of provider, database path or name, schema and table. Two logical references that reach the same tuple conflict. Source sharing is allowed. Separate environment manifests can intentionally target the same resource.

Phase 1 supplies lower snake case identifiers and the portable SQL reserved-word checks. The compiler preserves their spelling. It introduces no prefix, truncation, hashing or case folding. Local paths are lexical, case-sensitive, project-relative POSIX paths. Absolute paths are invalid in the metadata API. At execution time a consumer must supply the project root and check containment after filesystem resolution. Additional provider-specific limits, reserved words and object creation belong to the relevant adapter or emitter. The current contract has no product dependency declarations or credential fields. Keep descriptions, tags and accepted values free of secrets because the manifest preserves authored text.

## Canonical bytes and version evolution

The serializer writes UTF-8 JSON using two-space indentation, lexicographically sorted object keys, LF line endings and exactly one final LF. It writes Unicode text directly with JSON escaping of control characters. Enumeration values use their literal strings. Nullable fields are present as JSON null. Empty collections are arrays. The type system has no floating-point data values. Decimal precision and scale are base-ten JSON integers.

Products, tags, not-null names, accepted strings and the collection of distinct unique tuples sort lexicographically by Unicode code point. Accepted-values checks sort by column then by their sorted values. Column declaration order, primary key order and member order inside each unique tuple retain their meaning. Cron text and free text retain their validated spelling. Input file paths, unused environment bindings, system time and execution state do not enter the artifact.

The wire version evolves independently of the metadata API and Python package. Consumers select the exact version they support. Any change to the wire shape, field meaning or canonical bytes for previously valid inputs requires a new manifest version and reviewed golden examples. To migrate, compile the authored registry with the new compiler into a separate directory, validate the artifact and update consumers before switching their input. Consumers needing a content digest may hash the complete canonical file. V1 embeds no fingerprint.

## Publication

`mdp compile --env NAME` writes `artifacts/manifest.NAME.json` relative to the invocation directory. `--output-dir DIR` designates a different directory. The reserved filename remains fixed. Git ignores the default artifact directory. The checked-in fixtures are maintained as reviewed test expectations. Schema regeneration and tests leave those fixtures untouched.

Compilation validates every product and the complete environment before publishing. The writer validates the serialized payload, writes a temporary file in the output directory, closes it and atomically replaces the reserved filename. An existing target must be a regular, valid v1 manifest for that environment. Invalid, foreign or symlinked targets cause an error. Choose an output path with no traversal components or symlinked ancestors. Only the reserved target and the writer's temporary file are touched.

A successful replacement removes stale products from that environment's snapshot. Other environment files remain available until their owner removes them. A failed compile leaves the previous successful snapshot in place. Consumers should check the command exit status before using the target. Concurrent compiler runs can only publish complete files, with the last successful replacement winning. The directory must be under the publisher's control. Atomic replacement provides visibility to readers. Crash durability, arbitration between competing registry revisions and cleanup of temporary files left by process termination are outside the contract.

## Logical plan

`mdp plan --env NAME --json` returns `plan_version` (currently `1`), environment and an ordered array of products with their actions. Within the plan the stable action key consists of environment, product identity and action kind. Every action includes its typed configuration. Actions appear in the following order.

| Kind | Condition | Status and intent |
| --- | --- | --- |
| `source_binding` | Always | `resolved` records a successful metadata binding. Storage availability requires execution. |
| `prepare_destination` | Always | `deferred` describes the target relation and namespace. |
| `ingest_files` | Always | `deferred` describes the requested ingestion behavior. |
| `schedule_runs` | Schedule present | `deferred` captures the schedule and retry settings. |
| `check_quality` | Effective checks or freshness present | `deferred` requests evaluation by a future consumer. |
| `apply_governance` | Policy present | `deferred` records desired classification and retention. |

The text view renders the same actions. Planning queries no provider state and executes no actions. An in-process consumer can call `metadata_platform.compiler.planner.plan(manifest)` on a validated artifact.
