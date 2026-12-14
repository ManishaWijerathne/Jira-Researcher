# Security policy

## Scope

This is a local-only research demonstration, **not** a hardened multiuser service. The HTTP server has no authentication, is bound to `127.0.0.1`, and must never be reverse-proxied or publicly deployed. CORS is not enabled, and write requests require JSON content type and a local Origin when provided; this does not constitute production authentication or enterprise access control.

## Reporting vulnerabilities

Please do **not** publish exploitable details, secrets or private data in a public issue. Use GitHub's private vulnerability reporting / Security Advisory mechanism if it is enabled for this repository. If it is unavailable, contact the maintainer through their GitHub profile before sharing details. There is no formal response-time SLA.

## Data handling

- Only fictional fixtures are included. Local imports remain on the operator's machine. Any non-public data requires the operator's authorization and local access controls.
- The local SQLite database is ignored by Git, but that alone is not sufficient access protection. Use an appropriately restricted directory and backups, and do not serve it from a shared machine.
- Verify all data and test specifications before using them in real workflows. Do not treat model statuses, synthetic approvals or Jira comments as independent verification of execution.
- This project does not fetch Jira, P4, external APIs, URLs or run user-provided Tcl/RTL.

This policy will need substantial revision if a real multiuser release or network connector is introduced.
