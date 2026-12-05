# Metadata-Driven Data Platform

An open-source project for onboarding data products from version-controlled metadata. The target is a shared contract for ingestion, infrastructure inputs, orchestration, and analytical tests. The control plane validates product contracts, resolves environment bindings and compiles a portable, typed manifest offline.

## Run locally

From the repository root, with uv and Make installed:

```sh
uv python install 3.12
make install
uv run --locked mdp --help
uv run --locked mdp --version
uv run --locked mdp validate --config configs/data_products
uv run --locked mdp validate --env local
uv run --locked mdp compile --env local
uv run --locked mdp plan --env dev
uv run --locked mdp inspect ecommerce.orders --env local
make check
```

The example product `ecommerce.orders` binds to a local landing directory and DuckDB file in `local`, or to illustrative S3 and Snowflake names in `dev`. Compilation writes `artifacts/manifest.local.json`. Plan and inspect read the registry without writing artifacts. Use `plan --json` for structured actions. Inspect prints normalized product JSON. Local ingestion is planned for Phase 3.

## Project guide

| For | Read |
| --- | --- |
| Current capabilities, verification and next task | [Engineering handoff](docs/project-status.md) |
| Component ownership and target diagram | [Architecture](docs/architecture.md) |
| Milestones and acceptance criteria | [Roadmap](docs/roadmap.md) |
| Manifest format, reader and logical plans | [Compiled manifest v1](docs/compiled-manifest.md) |
| Product fields and environment bindings | [Metadata specification](docs/metadata-specification.md) |
| Development commands and CLI conventions | [Development guide](docs/development-guide.md) |
| Contribution and disclosure | [Contributing](CONTRIBUTING.md) and [security](SECURITY.md) |

Licensed under the [Apache License 2.0](LICENSE).
