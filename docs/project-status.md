# Engineering handoff

## Phase 1 · Offline metadata validation

The `mdp validate` command reads a product registry and optionally resolves one environment. The implementation covers the `mdp/v1alpha1` DataProduct and Environment contracts, safe YAML parsing, field and cross-field validation, registry path and identity checks, and collisions on resolved destination tables. Help and version retain their Phase 0 interfaces.

The default registry is `configs/data_products`. Use `--env local` or `--env dev` to validate the corresponding example bindings. Success exits 0, metadata or registry errors exit 1, and argument errors exit 2. Validation reads only metadata. The [specification](metadata-specification.md) defines defaults, path grammar, numeric UTC schedules, SQL name restrictions and logical timestamp precision. The [development guide](development-guide.md) covers the CLI and schema regeneration.

Both JSON Schemas are checked in under `schemas/mdp/v1alpha1/` and included in the source distribution. A byte-for-byte regeneration test checks drift. The examples link to their schemas for editor support. CI exercises local and cloud metadata fixtures and validates a registry with the installed wheel outside the checkout.

## Verification on 2026-12-05

macOS arm64, CPython 3.12.14, uv 0.12.21. Before editing Phase 1 code or dependency declarations, the Phase 0 locked install, complete quality suite (5 tests), hook configuration and sdist/wheel build passed again. The baseline foundation commit is `7d500d3`.

| Phase 1 command or check | Observed result |
| --- | --- |
| `uv lock --check --offline` | Portable PyPI lock accepted, 37 packages including the project. |
| `make check` with the verification environment described below | Ruff lint and format passed. Strict mypy 2.4.1 found no issues in 13 source files. Pytest 9.1.1 passed all 95 tests with 98% statement coverage. CLI help, version and both environment smoke checks passed. |
| `make schemas` and schema drift test | Both regenerated documents matched the checked-in JSON. |
| `uv run --locked pre-commit validate-config` and `git diff --check` | Passed. |
| `make build` | Built the sdist and wheel. Both schemas were present in the sdist. |
| Installed-wheel smoke test | Installed the wheel into a separate Python 3.12 environment. Outside the checkout, the wheel validated the copied orders registry with both local and dev bindings. |
| Clean `uv sync --locked` in the sandbox | Blocked at wheel download. Shell DNS could not resolve `files.pythonhosted.org`. The GitHub Actions API was also unreachable, so a hosted Linux result remains unverified. |

The verification suite used the existing Phase 0 development environment, the locked Pydantic 2.14.3 runtime and its locked dependencies from an installed Python 3.12 distribution, and the PyYAML stubs from the locked release’s upstream source. `UV_NO_SYNC=1` and a temporary `PYTHONPATH` supplied these to `make check`. The new lock was resolved using an offline index snapshot of published PyPI artifact records and package metadata. It references public PyPI and contains no local paths. [Pydantic artifact records](https://github.com/fastapi/fastapi/blob/1e50bf96788a5103c0ae3a3b78d3ef52b390d2cd/uv.lock) · [PyYAML stub release](https://pypi.org/project/types-PyYAML/6.0.12.20260724/)

## Remaining verification and next task

- Run `make install check build` from a clean environment with PyPI access and record the hosted Linux CI result when available.
- JSON Schema covers document structure. The Python validator additionally enforces semantic and cross-file constraints. Bindings are compared lexically. Database permissions, data quality, timestamp conversion and runtime filesystem containment require later adapter tests.
- The next engineering task, upon authorization for Phase 2, is to specify the versioned intermediate representation, deterministic ordering, portable naming and generated artifact ownership before implementing compilation. Phase 1 provides validated models and single-environment binding resolution as inputs.
