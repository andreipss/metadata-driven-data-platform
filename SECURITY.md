# Security

Development currently targets the default branch. The project has no stable release or deployed service.

Report a suspected vulnerability privately to a maintainer. On GitHub, use **Security → Report a vulnerability** when private reporting is enabled. If unavailable, request a private contact channel in a public issue and omit the vulnerability details. Include the affected revision, impact and a minimal synthetic example in the private report.

Registry files are intended as untrusted input. Phase 1 must use safe YAML loading, reject duplicate keys and validate identifiers and path boundaries. Metadata must never contain executable hooks or secrets. Future deployment work requires scoped identities, protected state and explicit production approval.
