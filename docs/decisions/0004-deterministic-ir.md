# 0004 · Compile through a typed intermediate representation

## Status

Accepted

## Context

Independent YAML readers in each integration can disagree on defaults, order, resolved names and product identity.

## Decision

Compile validated inputs plus one selected environment into a normalized, versioned IR. Make each emitter consume that IR. Exclude timestamps, randomness, secrets and absolute host paths from compiled artifacts.

## Alternatives considered

Direct templating into each target is shorter initially. It repeats normalization and hides semantic drift between outputs.

## Consequences

Golden artifacts can detect behavioral changes. Stable ordering and collision checks become part of the compiler contract.

## Trade-offs

The extra representation needs a schema and migrations. Independent wire models and regression fixtures require maintenance as the input API evolves.

## Phase 2 resolution

Use frozen Pydantic models and tuples for the public IR. Reuse scalar identifier, path, cron and decimal rules. Dedicated compiled models let the authored API and manifest evolve independently. Pydantic supplies JSON validation and Schema export from the same types. Using dataclasses alone would require a separate strict JSON reader.

Publish a single versioned JSON snapshot per environment. One atomic replacement couples conflict checks and publication across products and removes obsolete entries on success. Per-product files would require an index and stale-file handling. Consumers of very large registries may eventually need partitioned artifacts. The current reader loads an environment into memory.

Keep the lexical naming policy from Phase 1. Physical bindings already distinguish targets. Adding an environment prefix or imposing a common provider length would change the intended destinations. Logical plans report resolved bindings and deferred capabilities. A later infrastructure plan needs provider state and separate authorization.

The manifest specification defines byte ordering, artifact ownership and the consumer migration procedure. This completes the original decision within its accepted scope. [Compiled manifest v1](../compiled-manifest.md)
