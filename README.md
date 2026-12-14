# Jira Knowledge Lab — synthetic engineering intelligence demo

A **runnable, local-only** proof of concept for the Jira research → engineer-reviewed knowledge → technical cards → patch/single-Jira test-planning architecture.

> **All Jira keys, changelists, patch memberships, tool logs, approvals and test results are fictional examples.** No Synopsys or customer data, credentials, real Jira API, Perforce, LLM, URT, or PV integration is included.

## Run locally

Requires **Python 3.11+**. No `pip install` needed.

```bash
python app.py
```

Open **http://127.0.0.1:8765**. The demo stores its SQLite DB under `.local/demo.sqlite3`, ignored by Git. To select a different port: `python app.py --port 8766`.

Run tests:

```bash
python -m unittest discover -s tests -v
```

## What to try

1. **Knowledge explorer**: search `waiver`, `VARIABLE_NAME`, `ExprSize`, `Tcl`, or `CDC`. By default only synthetic reviewed facts appear. Enable *Include hypotheses* to see uncertainty-labeled leads. Open any case and inspect the article, claims, citation origin, caveats and PV/URT history.
2. **Patch test planner**: select `PATCH-DEMO-A`, topic `waiver`, then **Generate plan**. It includes `DEMO-101` and `DEMO-102` from the synthetic patch manifest and excludes unrelated `DEMO-104`. Download the traceable, unexecuted test-plan JSON.
3. **Unverified links**: select `PATCH-DEMO-B`. `DEMO-101` is shown only as an unverified association; it is not counted as part of the patch. Topic `waiver` will not find an authoritative included waiver issue.
4. **Single-Jira planner**: select `DEMO-102`, generate a plan. Each candidate scenario traces to a claim, evidence ID and source origin. Existing before/after URT records are preserved separately.
5. **Revocation gate**: click **Flag for review** inside any case; enter a note. The append-only review draft immediately removes the case from normal discovery and evidence retrieval. Use **Reset sandbox** to restore the original fictional dataset. A real publication approval flow is intentionally not simulated.

## Architecture

```text
Fictional original investigation report
  └─ SQLite runs + immutable source evidence
       └─ synthetic curated claims + reviewer caveats
            ├─ readable case article
            ├─ searchable technical cards
            ├─ patch membership (manifest vs unverified link)
            └─ structured test executions (reported vs direct log)
                  └─ deterministic test-planning specifications
                       └─ downloadable JSON with claim/evidence trace
```

Backend: `knowledge.py` (SQLite schema, import fixtures, search, review gate, planner), `app.py` (standard-library HTTP server). Frontend: `static/` (HTML, CSS, plain JavaScript). Fixture: `demo_data/synthetic_cases.json`. Tests: `tests/test_demo.py`.

## Scope / honest limitations

- **Not** the complete company investigator implementation: there is no real Jira/P4/URT data import, LLM, embedding/vector search, authenticated multiuser review, production ACL, or live test execution.
- Search is **lexical**, not semantic or hybrid. Its purpose is to show how article/cards resolve to structured claims, not benchmark retrieval quality.
- Test plans are deterministic **candidate specifications**, **not executable SystemVerilog/Tcl suites**. They contain objectives, conditions, expected checks and links to synthetic reviewed evidence; an engineer must design fixtures/oracles and validate before execution.
- Source origin and result provenance are explicit. A `jira_reported` PV pass is not equivalent to directly verified URT output.
- Patch membership uses exact fictional manifest records, never similarity alone. Unverified release links are shown separately.
- Review events are immutable draft entries and make an edition undiscoverable; full reviewer authentication, corrected-claim promotion, re-signoff, and edition activation require enterprise integration.
- Web server binds to **127.0.0.1**, is intended for local demonstration only, and must not be internet-exposed.

## Planned next steps in the real project

Preserve the existing `jr` investigator. Add binding from its frozen run/report IDs and engineer-reviewed F-items to the knowledge contracts; implement source-aware review and corrections, explicit case editions, URT execution ingestion with proper snapshots, PostgreSQL persistence, hybrid retrieval, and authorized test-generation adapters. Security and migration approvals must precede shared PV Assist/Cursor publication.

Based on the user-supplied *Jira Engineering Knowledge & Test Intelligence* implementation plan. This repository contains independently developed, fabricated demonstration data—not copied proprietary project contents.
