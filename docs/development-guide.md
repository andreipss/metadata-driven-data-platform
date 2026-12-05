# Development guide

## Environment and checks

Use uv and Python 3.12. The initial compatibility range covers the 3.12 series. Expand it with a CI matrix after checking integrations. Use the repository root for all Make targets. The development group holds test and static-analysis tools. Typer is the sole direct runtime dependency. Pydantic and PyYAML enter the runtime with the loader and models.

| Command | Effect |
| --- | --- |
| `uv python install 3.12` | Install the interpreter if needed. |
| `make install` | Synchronize the development environment using the lock. |
| `make test` | Run pytest, measure package coverage and list uncovered lines. |
| `make lint` / `make format-check` | Run read-only Ruff checks. |
| `make format` | Apply Ruff formatting. |
| `make typecheck` | Run strict mypy on production code and tests. |
| `make smoke` | Run the installed CLI's help and version options. |
| `make check` / `make build` | Run the quality suite / create wheel and sdist under `dist/`. |
| `uv run --locked pre-commit install` | Enable local hooks in this clone. |
| `uv run --locked pre-commit run --all-files` | Check tracked Python files with the project's Ruff installation. |

Update dependency declarations and `uv.lock` together. Use `uv lock --upgrade-package NAME` for a targeted upgrade and review the diff. Rebuild and smoke-test the wheel after changing entry points. CI installs the wheel into a second environment and invokes it outside the checkout. The build uses the src-layout support in the [uv build backend](https://docs.astral.sh/uv/concepts/build-backend/).

## CLI contract

Current operations read installed package metadata or render argument help. Successful output goes to stdout. Usage diagnostics go to stderr. Exit codes are 0 for success and 2 for invalid usage, including a bare invocation. Unknown commands fail.

| Interface | Inputs | Successful output and side effects |
| --- | --- | --- |
| `mdp --help` | None | Usage and supported options. No writes. |
| `mdp --version` | None | One line containing `mdp <distribution version>`. No writes. |

Proposed commands below require separate implementation and tests. Use exit 1 for validation or execution failure and exit 2 for argument errors. Diagnostics should identify the product, file and field when applicable. Standard Python logging should emit runtime diagnostics to stderr and keep machine-readable stdout clean. A structured logging format becomes useful when execution events exist.

| Proposed interface | Input and output contract | Side effects |
| --- | --- | --- |
| `validate --config PATH [--env NAME]` | Validate a registry. A selected environment adds binding checks. Print a summary or actionable diagnostics. | Read-only and offline. |
| `compile --env NAME` | Resolve registry and environment, emit deterministic manifests and report their paths. | Write generated artifacts to a designated directory. |
| `plan --env NAME` | Print a logical plan from the IR. | Read-only and offline. |
| `inspect DOMAIN.NAME --env NAME` | Print one resolved product or fail on unknown identity. | Read-only and offline. |
| `ingest DOMAIN.NAME --env NAME` | Run an explicit ingestion batch and return a batch summary. | Data and audit/checkpoint writes in the selected environment. |
| `demo --env local` | Generate synthetic input and execute the local example. | Local files and database writes under the demo root. |

## Test boundaries

Unit tests cover deterministic behavior and usage contracts. Add integration tests at provider and persistence boundaries. Reserve end-to-end tests for complete product workflows. Require explicit selection for future paid integration suites. Keep fixtures synthetic or document their public provenance.
