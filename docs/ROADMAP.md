# Roadmap and maintainer priorities

This repository is an **early-stage public OSS demonstration**. The items below are proposed community work, **not shipped features**, external deployments, or evidence of users.

## Implemented

- Local, dependency-free knowledge explorer and deterministic test-plan JSON generation.
- Four fictional evidence-backed cases, two example patch manifests and explicit PV/URT provenance labels.
- Portable, validated JSON import to SQLite; offline CLI search, planning and retrieval regression checks.
- Unit tests and GitHub Actions for Python 3.11–3.13.
- Local append-only review drafts that revoke active discovery until a sandbox reset.

## Next contributions (help wanted)

1. **Human review lifecycle**: immutable review-item revisions, reviewer notes, corrected claim approval, active case-edition pointers, and accessible UI flows.
2. **Multi-citation evidence model**: preserve exact source revision identifiers, offset/line/column anchors, conflicting evidence and proper access scope.
3. **Structured coverage matrix**: distinguish tested conditions, missing coverage and candidate test combinations across patch members.
4. **Retrieval evaluation**: larger human-labeled benchmark with adversarial terminology, source attribution and cross-case queries; compare keyword, full text, and hybrid search.
5. **Export**: produce a versioned Markdown test plan and machine-readable test specifications with validated expectations.

## Later / research

- SQLite/PostgreSQL backend abstraction and audited migrations.
- Permission-aware Jira, source-control and test-result adapters **only in authorized environments**.
- Template-based SystemVerilog/Tcl test generation with reviewable expected oracles.
- Multiuser ACL, signoff and threat model; private deployment patterns.
- Optional locally hosted embeddings, citation-grounded answer synthesis and secure integration APIs.

## Quality bar

For any proposed feature: include deterministic regression tests, document caveats, preserve provenance, avoid suggesting an unrun test passed, and don't introduce proprietary fixtures. See [CONTRIBUTING.md](../CONTRIBUTING.md) and [ARCHITECTURE.md](ARCHITECTURE.md).
