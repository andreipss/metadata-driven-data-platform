# Engineering handoff

## Phase 0 · Foundation implemented, locked verification pending

The repository began empty. Git is initialized on `main` with no commits or remotes at handoff. The installable distribution is `metadata-driven-data-platform` version `0.1.0a0`, import package `metadata_platform`, executable `mdp`. Initial Python support covers 3.12.x. Expand support only with dependency and CI evidence.

Delivered the src-layout CLI, baseline tests, uv packaging and lock, Make targets, pre-commit configuration, read-only GitHub Actions workflow, Apache 2.0 license and contributor guidance. The [architecture](architecture.md), [six ADRs](decisions/), [roadmap](roadmap.md) and [draft specification](metadata-specification.md) guide subsequent work. The sample orders product has local and illustrative cloud environment bindings. Metadata processing and data-plane execution start in later phases.

## Verification on 2026-12-05

Host: macOS 26.6.2 arm64, uv 0.12.21, managed CPython 3.12.14. A writable temporary cache was used. Checks below distinguish the locked project environment from an isolated wheel environment assembled with available local packages and upstream release sources.

| Command or check | Observed result |
| --- | --- |
| `git init -b main` | Initialized an empty local repository. |
| `uv lock --offline` against a temporary index snapshot | Resolved the project and 31 registry packages for Python 3.12. |
| `uv lock --check --offline`, `uv tree --locked --offline`, `uv sync --locked --offline --dry-run` | Passed against the final portable lock. Verified all 157 distribution URL and SHA-256 pairs against the snapshot records. |
| `make build` | Created an sdist and a wheel from that sdist. Inspected both archives and the installed entry point and license. |
| `uv pip install --offline --no-deps --python <isolated-python> dist/*.whl` | Installed the project wheel. Runtime dependencies were supplied separately. |
| `mdp --help` and `mdp --version` outside the checkout | Both exited 0. Version output was `mdp 0.1.0a0`. Exercised Typer 0.17.3 / Click 8.1.8 and the locked Typer 0.20.1 / Click 8.4.2 release sources. |
| `python -m pytest -p pytest_cov.plugin` in the wheel environment | 5 passed with pytest 9.2.0, pytest-cov 7.1.0 and coverage 7.17.3 using its Python tracer. All 10 executable package statements were covered. Tests cover help, version, bare invocation, unknown command and unknown option. |
| `python -m mypy` with available release sources | Strict mypy 1.18.2 reported no issues in 3 source files. The lock selects mypy 2.4.1. |
| `pre-commit validate-config` | Passed with pre-commit 4.6.1. The five YAML files for the registry, CI and hooks also parsed successfully. Registry parsing here checks YAML syntax only. |
| `uv sync --locked` and `make -k check` | Blocked before tool execution. Shell DNS could not resolve `files.pythonhosted.org` to download the locked wheels. The normal live resolve also failed DNS for `pypi.org`. |
| `uv format --check --version 0.17.6` | The standalone Ruff binary was absent from cache. Download from the GitHub release also failed shell DNS. Ruff lint and format have no local pass recorded. |

For the offline resolution, release requirements came from PyPI, tagged upstream sources and installed distribution metadata. Candidate versions and published artifact records came from a public lock snapshot. uv resolved the dependency graph against those records. The final lock uses the canonical PyPI index and excludes the temporary resolver metadata. The snapshot was only a source of package records. [Artifact record provenance](https://github.com/PrefectHQ/prefect/blob/42dc77457ad1f12b6bb55524c696ab8eda27be82/uv.lock)

## Pending acceptance and decisions

1. On a host with PyPI access, run `make install`, `make check`, `uv run --locked pre-commit validate-config` and `make build`. Record the locked results before closing Phase 0. Hosted Linux CI will be verified after authorized publication.
2. The CLI currently implements help and version. The registry examples have no executable validator, enforcement, JSON Schema or generated artifacts. Local ingestion and cloud behavior remain unverified.
3. Before Phase 1 implementation, settle the supported cron grammar, portable reserved identifiers and timestamp precision. The draft precedence binds physical references through a single explicitly selected environment.
4. Defer IR wire format and output ownership to Phase 2, checkpoint transaction and writer concurrency to Phase 3, and Terraform state/approval boundaries to Phase 6.

Suggested commit after review: `chore: establish the Phase 0 platform foundation`.

## Continuation prompt for Phase 1

> Implement Phase 1 only in the existing metadata-driven-data-platform repository. First read AGENTS.md, README.md, docs/architecture.md, docs/roadmap.md, docs/project-status.md, docs/metadata-specification.md and the accepted ADRs. Inspect the CLI, tests, lock and example registries. Verify and record any outstanding Phase 0 locked checks. Implement strict Pydantic v2 product and environment models, safe single-document YAML loading with duplicate and unknown key rejection, offline semantic validation, safe identifiers and paths, environment reference resolution and registry identity and destination conflict checks. Export versioned JSON Schema for both kinds and add mdp validate with clear file/field diagnostics and documented exit codes. Cover valid and invalid registries, determinism of diagnostics, schema drift and CLI behavior. Update the lock, examples, documentation, changelog and engineering handoff. Run the quality suite and report actual results. Keep compilation, ingestion, infrastructure, Dagster and dbt for their assigned phases. Obtain explicit authorization before committing, pushing or provisioning.
