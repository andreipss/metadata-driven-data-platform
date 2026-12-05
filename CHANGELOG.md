# Changelog

## Unreleased

- Added `mdp compile`, `mdp plan` and `mdp inspect` for offline environment snapshots, desired-state plans and normalized product inspection.
- Published manifest v1, a validated Python reader, JSON Schema and local/dev golden examples. The compiler preserves portable bindings and ordered schemas, and normalizes effective quality requirements.

- Added `mdp validate [--config PATH] [--env NAME]` for offline contract, registry and environment validation with field-level diagnostics.
- Published JSON Schemas for `mdp/v1alpha1` DataProduct and Environment. The first implemented contract defines safe relative paths, the portable SQL name rules, numeric UTC cron syntax and logical timestamp precision.

- Added the installable `metadata_platform` package and CLI help and version options.
- Added the Python 3.12 development workflow, baseline CLI tests and GitHub Actions checks.
- Documented the target architecture, implementation milestones and draft `mdp/v1alpha1` product and environment contracts.
