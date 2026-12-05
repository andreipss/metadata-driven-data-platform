# Development guide

## Environment and checks

Use uv and Python 3.12. The initial compatibility range covers the 3.12 series. Expand it with a CI matrix after checking integrations. Use the repository root for all Make targets. The development group holds test and static-analysis tools. The CLI uses Typer, PyYAML and Pydantic v2. The schema drift test regenerates the authored and compiled JSON Schemas in a temporary directory.

| Command | Effect |
| --- | --- |
| `uv python install 3.12` | Install the interpreter if needed. |
| `make install` | Synchronize the development environment using the lock. |
| `make test` | Run pytest, measure package coverage and list uncovered lines. |
| `make lint` / `make format-check` | Run read-only Ruff checks. |
| `make format` | Apply Ruff formatting. |
| `make typecheck` | Run strict mypy on production code and tests. |
| `make smoke` | Exercise help, version, validation, compile, plan and inspect. Writes the default local manifest. |
| `make schemas` | Regenerate the two authored schemas and manifest v1 schema. |
| `make check` / `make build` | Run the quality suite / create wheel and sdist under `dist/`. |
| `uv run --locked pre-commit install` | Enable local hooks in this clone. |
| `uv run --locked pre-commit run --all-files` | Check tracked Python files with the project's Ruff installation. |

Update dependency declarations and `uv.lock` together. Use `uv lock --upgrade-package NAME` for a targeted upgrade and review the diff. Rebuild and smoke-test the wheel after changing entry points. CI installs the wheel into a second environment and invokes it outside the checkout. The build uses the src-layout support in the [uv build backend](https://docs.astral.sh/uv/concepts/build-backend/).

## CLI contract

Successful output goes to stdout. Validation failures produce file and field diagnostics on stderr and exit 1. This includes an empty registry, an invalid environment selector and file read failures. Argument errors, such as a missing option value or an unknown command, exit 2. Success exits 0. YAML parser errors include source locations where available.

| Interface | Inputs | Successful output and side effects |
| --- | --- | --- |
| `mdp --help` | None | Usage and supported options. No writes. |
| `mdp --version` | None | One line containing `mdp <distribution version>`. No writes. |
| `mdp validate [--config PATH] [--env NAME]` | Product directory (default `configs/data_products`) and optional environment name | Count of validated products and selected environment. Read-only and offline. |

From any working directory, pass the registry directory with `--config`. The reader discovers YAML files recursively and checks their paths against the identities they declare. With `--env`, the sibling `environments/<name>.yaml` supplies location and database bindings. The destinations referenced by two different database keys can still collide if both keys refer to the same physical table. Checks use only registry files and never open the declared data locations.

Compilation, planning and inspection require `--env NAME` and accept the same optional `--config PATH`. All three resolve and validate the entire registry. A conflicted sibling also fails a request to inspect a product. Domain errors and I/O failures use stderr and exit 1. Missing arguments and option errors exit 2. Success exits 0.

| Interface | Stdout | Filesystem effect |
| --- | --- | --- |
| `mdp compile --env NAME [--output-dir DIR]` | Product count, environment and manifest path | Writes `DIR/manifest.NAME.json` atomically. Default directory is `artifacts` under the invocation directory. |
| `mdp plan --env NAME [--json]` | Desired actions in text or a complete JSON plan document | Read-only. Compiles current inputs in memory. |
| `mdp inspect DOMAIN.NAME --env NAME` | One complete compiled product as JSON | Read-only. Compiles current inputs in memory. |

Only JSON goes to stdout in machine-readable modes. To consume a previously published file, use the Python manifest reader. [Manifest specification and examples](compiled-manifest.md)

Future commands require separate implementation and tests.

| Proposed interface | Input and output contract | Side effects |
| --- | --- | --- |
| `ingest DOMAIN.NAME --env NAME` | Run an explicit ingestion batch and return a batch summary. | Data and audit/checkpoint writes in the selected environment. |
| `demo --env local` | Generate synthetic input and execute the local example. | Local files and database writes under the demo root. |

## Test boundaries

Unit tests cover deterministic behavior and usage contracts. Add integration tests at provider and persistence boundaries. Reserve end-to-end tests for complete product workflows. Require explicit selection for future paid integration suites. Keep fixtures synthetic or document their public provenance.
