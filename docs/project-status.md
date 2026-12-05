# Engineering handoff

## Current phase · Phase 2 complete

The control plane compiles one validated, environment-resolved registry into a frozen manifest v1. The published file is the handoff for ingestion and platform integrations. The local example resolves to `data/landing/orders/` and `bronze.orders` in `data/ecommerce.duckdb`. The same identity resolves to the example S3 prefix and `ecommerce_dev.bronze.orders` in dev. The next milestone is local file ingestion using this manifest. [Manifest specification and reader](compiled-manifest.md) · [Local golden](../tests/fixtures/compiled/manifest.local.json) · [Dev golden](../tests/fixtures/compiled/manifest.dev.json)

Phase 1 originally returned validated products after discarding its checked bindings. The shared registry now exposes `resolve_registry` for the compiler and retains its previous `validate_registry` API and diagnostics. Resolution, portable naming and destination conflict checks use the existing contract. The first six ADRs remain accepted. ADR 0004 now records artifact ownership and version evolution.

The compiler preserves ordered schema and composite keys, expands schema-implied checks, deduplicates equivalent checks and emits a canonical environment snapshot. `mdp plan` and `mdp inspect` compile in memory. Planning exposes resolved metadata and deferred actions. Inspection prints the complete normalized product as JSON. The default `artifacts/` output directory is ignored. Tests own the two checked-in golden files.

### Verification on 2026-12-05

macOS arm64, CPython 3.12.14 and uv 0.12.21. The initial worktree was clean on `main` at `d000d87`. The following local commands used `UV_CACHE_DIR=.uv-cache`. No project dependency changed.

| Command or boundary | Observed result |
| --- | --- |
| Baseline `make install`, `make check`, `uv lock --check --offline` | Locked environment synchronized. All 95 pre-existing tests passed with 98% statement coverage. Ruff, strict mypy, help, version and both validation smoke checks passed. |
| Final `make schemas`, `make check` | Authored schemas retained their bytes. All three schema drift checks passed across the two schema tests. Ruff lint and format passed. Strict mypy passed on 22 source and test files. All 130 tests passed with 98% statement coverage. CLI smoke covered help, version, both environment validations, local compile, dev plan JSON and local inspect. |
| Fresh processes, two checkout roots and two hash seeds | Local outputs matched the reviewed golden byte-for-byte. Unit tests also permuted discovery order, mapping order, tags, check order and accepted values. Ordered columns and composite-key semantics survived compilation. |
| Publication and offline tests | Invalid registries and an injected atomic-replace failure preserved the previous snapshot. Removing a product removed it from the next successful snapshot. Tests rejected invalid, foreign and symlink targets. Compile, plan and inspect passed with network operations blocked and a synthetic credential marker absent from output. |
| `uv run --locked pre-commit validate-config`, `uv run --locked pre-commit run --all-files`, `git diff --check` | Hook configuration and both repository hooks passed. Git reported no whitespace errors. |
| `make build` and archive inspection | Built a wheel and sdist. The wheel contains the compiler modules. The sdist includes the two authored schemas and the manifest schema. |
| Fresh wheel environment | Sandboxed DNS initially blocked package downloads. After network approval, `uv sync --locked --no-dev --no-install-project` installed the locked runtime into a temporary environment. `uv pip install --offline --no-deps --python <wheel-env>/bin/python dist/*.whl` installed the wheel. From a separate directory with copied configs, help, version and validate passed. Both environments compiled to the golden bytes. Their plan and inspect JSON matched the installed reader and planner. |
| Independent schema validation | A temporary QA installation of `jsonschema==4.26.0` validated the exported Draft 2020-12 schema and both golden artifacts. The project and its tests require no extra schema dependency. |

SHA-256 of the complete reviewed local file is `41fba38628bba22bed052ecde1425dbb952db61af592e9c393301e76d4e96688`. Dev is `b3087ed1f88fdc207ca9f1ac347ac295bf34db2f45e56f2d718f9a769d4c35af`. These are verification results. The wire format excludes digests.

### Limitations, open decisions and next task

- Hosted Linux CI for these workspace changes is unverified. Local checks and the out-of-checkout wheel test passed. The workflow now exercises the compiled wheel and compares its local output to the golden.
- The snapshot and reader operate in memory. Publication assumes a publisher-controlled directory and a filesystem supporting same-directory atomic replacement. Concurrent successful writes use last-replacement-wins semantics. Competing revision selection and crash durability require additional design if a deployment service needs them.
- Bindings and conflicts are lexical within one environment. The compiler does not inspect filesystem aliases, storage availability or live provider identifier limits. Scheduling, governance and quality fields describe desired behavior. Provider conformance and enforcement need their own tests.
- The Phase 3 starting point is `read_manifest` and its file-source and DuckDB relation variants. Decide immutable file identity, changed-content handling, transaction boundaries, writer concurrency, replay and cross-file duplicate-row policy before implementing the first adapter. Resolve paths under an explicit project root at execution time.
- The next milestone is a local synthetic Parquet to DuckDB Bronze slice with rollback/retry tests. Phase 3 implementation awaits explicit instruction.

## Phase 1 · Offline metadata validation

The `mdp validate` command reads a product registry and optionally resolves one environment. The implementation covers the `mdp/v1alpha1` DataProduct and Environment contracts, safe YAML parsing, field and cross-field validation, registry path and identity checks, and collisions on resolved destination tables. Help and version retain their Phase 0 interfaces.

The default registry is `configs/data_products`. Use `--env local` or `--env dev` to validate the corresponding example bindings. Success exits 0, metadata or registry errors exit 1, and argument errors exit 2. Validation reads only metadata. The [specification](metadata-specification.md) defines defaults, path grammar, numeric UTC schedules, SQL name restrictions and logical timestamp precision. The [development guide](development-guide.md) covers the CLI and schema regeneration.

Both JSON Schemas are checked in under `schemas/mdp/v1alpha1/` and included in the source distribution. A byte-for-byte regeneration test checks drift. The examples link to their schemas for editor support. CI exercises local and cloud metadata fixtures and validates a registry with the installed wheel outside the checkout.

### Phase 1 verification on 2026-12-05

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
