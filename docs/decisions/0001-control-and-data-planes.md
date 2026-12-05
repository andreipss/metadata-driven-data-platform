# 0001 · Separate control and data planes

## Status

Accepted

## Context

Product registration needs reviewable validation even when a warehouse is unavailable. Runtime ingestion needs credentials and persistent audit state.

## Decision

Keep parsing, resolution and compilation offline. Pass compiled definitions to execution components. Obtain credentials only at execution or deployment boundaries.

## Alternatives considered

A single runtime could discover infrastructure and interpret raw metadata during every load. That couples validation to credentials and live state.

## Consequences

CI can reject bad inputs before deployment. Cloud access and ingestion failures belong to independently testable boundaries.

## Trade-offs

The contract between the planes needs explicit versioning and compatibility tests.
