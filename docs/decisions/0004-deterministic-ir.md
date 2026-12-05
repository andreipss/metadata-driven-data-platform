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

The extra representation needs a schema and migrations. Its wire format and ownership rules remain open for Phase 2.
