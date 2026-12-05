# 0002 · Use versioned declarative YAML

## Status

Accepted

## Context

A new product otherwise repeats source, destination and schema information across tools.

## Decision

Keep product YAML in Git. Use separate versioned environment bindings. Define a strict typed input model and export JSON Schema from it when Phase 1 lands.

## Alternatives considered

Python configuration permits arbitrary execution. A central database would add a service and a second change-review path.

## Consequences

Changes have a diff and an owner. Safe parsing, duplicate-key checks and semantic checks are part of the reader contract.

## Trade-offs

YAML is convenient to edit but implicit scalar typing and cross-file references require precise diagnostics.
