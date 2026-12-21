# Security policy

VERA 0.2.0 is a reference implementation, not a certified production safety system. Read the [threat model and mandatory deployment controls](docs/SECURITY.md) before adapting it.

## Reporting a vulnerability

Do not open a public issue containing secrets, private ledgers, production keys, or an unmitigated exploit. Contact the repository owner privately through GitHub with:

- the affected commit and component;
- the security boundary crossed;
- a minimal, non-destructive reproduction;
- observed versus expected behavior;
- any suggested mitigation.

Do not run tests against third-party deployments or expose real user data. The fixed key in the CLI is intentionally public demonstration material and is not itself a vulnerability; any deployment using it for authentication is unsafe.

## Scope of repository checks

CI validates reference-code behavior, formatting, schemas, examples, and documentation. It does not establish hardware security, cloud isolation, semantic correctness, physical safety, secure key custody, or the security of a downstream adapter.
