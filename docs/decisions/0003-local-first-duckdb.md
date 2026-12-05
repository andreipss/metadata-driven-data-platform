# 0003 · Exercise the local data plane with DuckDB

## Status

Accepted

## Context

Contributors need an affordable local example that can test real persistence, file ingestion and SQL.

## Decision

Use synthetic Parquet and a file-backed DuckDB database for the first vertical slice. Keep separate conformance tests for Snowflake.

## Alternatives considered

Cloud-only integration would impose credentials and cost on every contributor. Mocking a warehouse would skip transaction and type behavior.

## Consequences

Local tests can inspect committed data after retries. Real cloud tests remain necessary for COPY history, stages, privileges and warehouse-specific SQL.

## Trade-offs

Maintaining two adapters costs effort. Keep the shared logical contract small and document dialect-specific behavior.
