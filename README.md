# Metadata-Driven Data Platform

An open-source project for onboarding data products from version-controlled metadata. The target is a shared contract for ingestion, infrastructure inputs, orchestration, and analytical tests. The first milestone provides the Python package, the `mdp` command, and the development workflow.

## Run locally

From the repository root, with uv and Make installed:

```sh
uv python install 3.12
make install
uv run --locked mdp --help
uv run --locked mdp --version
make check
```

The version comes from the installed distribution. Help and version run without credentials or configuration. The e-commerce registry is a design fixture. Validation starts in Phase 1 and local ingestion in Phase 3.

## Project guide

| For | Read |
| --- | --- |
| Current capabilities, verification and next task | [Engineering handoff](docs/project-status.md) |
| Component ownership and target diagram | [Architecture](docs/architecture.md) |
| Milestones and acceptance criteria | [Roadmap](docs/roadmap.md) |
| Product fields and environment bindings | [Draft specification](docs/metadata-specification.md) |
| Development commands and CLI conventions | [Development guide](docs/development-guide.md) |
| Contribution and disclosure | [Contributing](CONTRIBUTING.md) and [security](SECURITY.md) |

Licensed under the [Apache License 2.0](LICENSE).
