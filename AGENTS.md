# Repository instructions

1. Read this file before modifying the repository. Read `README.md`, `docs/architecture.md`, `docs/roadmap.md` and `docs/project-status.md`.
2. Inspect the implementation, tests, current Git diff and applicable records under `docs/decisions/`. Respect accepted ADRs. Propose a superseding ADR for a material change.
3. Work only on the requested phase or task. Avoid unrelated refactoring, placeholder modules and commands without behavior.
4. Keep code original and use synthetic or documented public data. Keep metadata declarative and future compilation offline and deterministic.
5. Update relevant tests and documentation. Run the applicable Make targets and inspect their exit status. Never fabricate successful execution results.
6. Before completing a phase, update `docs/project-status.md` with commands, observed results, limitations, open decisions and the next task.
7. Never automatically provision paid cloud resources. Require explicit authorization for deployments. Keep infrastructure lifecycle separate from orchestration.
8. Never commit secrets. Obtain explicit authorization before committing or pushing changes.
