# 0006 · Start with a modular monolith and narrow adapters

## Status

Accepted

## Context

The first use cases share one metadata model and release cadence. Operational separation of services has no demonstrated benefit yet.

## Decision

Ship the control plane as one Python distribution. Add narrow Protocols or small interfaces alongside the first concrete adapters. Keep provider SDKs out of compiler imports.

## Alternatives considered

Microservices would add deployment and compatibility overhead. A universal provider base class would encode untested assumptions about future adapters.

## Consequences

Unit tests can exercise pure logic and integration tests can target actual adapter boundaries. Optional dependency groups follow concrete use cases.

## Trade-offs

Module boundaries need import discipline. Revisit distribution or plugin discovery only when independently released integrations require them.
