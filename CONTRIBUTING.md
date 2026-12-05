# Contributing

Start with the [engineering handoff](docs/project-status.md) and [roadmap](docs/roadmap.md). Choose one reviewable change within the active phase. Discuss contract changes, resource ownership or new dependencies in an issue or ADR before relying on them.

1. Install the locked environment and enable the local hooks using the [development guide](docs/development-guide.md).
2. Keep new production code typed. Add assertions at the boundary affected by the change and document user-visible behavior.
3. Run `make check` and `make build`. Include actual results, skipped checks and their reasons in the pull request.
4. Update examples and the changelog for contract or CLI changes. Record the engineering handoff at each phase boundary.

Submit original work that you have the right to contribute under Apache 2.0. Use synthetic data or identify the public source and its license. Keep employer code, private datasets, credentials and generated local state out of contributions.
