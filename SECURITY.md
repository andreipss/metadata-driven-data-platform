# Security

Development currently targets the default branch. The project has no stable release or deployed service.

Report a suspected vulnerability privately to a maintainer. On GitHub, use **Security → Report a vulnerability** when private reporting is enabled. If unavailable, request a private contact channel in a public issue and omit the vulnerability details. Include the affected revision, impact and a minimal synthetic example in the private report.

The offline validator treats registry files as untrusted input. It limits YAML size and depth, rejects aliases, merge keys, custom tags and duplicate keys, and checks identifiers and lexical path boundaries. Storage adapters must verify containment after filesystem resolution when they implement data access. Metadata must never contain executable hooks or secrets. Future deployment work requires scoped identities, protected state and explicit production approval.
