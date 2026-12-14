# Jira Knowledge Lab

**An open-source, offline reference implementation for turning engineering issue evidence into traceable regression-test proposals.**

[![CI](https://github.com/ManishaWijerathne/Jira-Researcher/actions/workflows/tests.yml/badge.svg)](https://github.com/ManishaWijerathne/Jira-Researcher/actions/workflows/tests.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-brightgreen.svg)

A research prototype for engineers who need to answer: **“What previously broke, what evidence supports that conclusion, and which regression scenarios should we test next?”**

Unlike simple vector search over issue summaries, this demo separates **source evidence**, **reviewed knowledge**, **patch membership**, **actual observed executions**, and **candidate test specifications**. It runs locally with **Python's standard library**; no LLM, API key, cloud database, or external service is required.

> **Privacy and scope:** All data committed to this repository is fabricated. No internal or customer Jira reports, RTL, P4 diffs, API credentials or private test logs are included. Imported packs remain local. This is not a production-ready, authenticated integration.

## What you can do

| Feature | Demonstrates |
| --- | --- |
| **Explore engineering knowledge** | Search active case cards; inspect provenance, caveats, readable case articles and exact source quotes. |
| **Draft patch-level regression plans** | Select patch members from explicit manifest relationships, filter by topic, and generate proposed test conditions/oracles with source trace links. |
| **Draft single-issue plans** | Use a selected case's reviewed claims and suggested scenarios to create an evidence-linked draft. |
| **Compare validation evidence** | Distinguish a *reported* PV pass from directly checked test logs and keep results from different builds as separate executions. |
| **Review and revoke** | Append a local review draft and immediately deactivate the published demo edition until reset; no silent fallback. |
| **Import your own knowledge packs** | Validate strict JSON and cross-record IDs, then atomically import into a separate local SQLite database with no source-code edits. |
| **Check retrieval behavior** | Run an explicit synthetic test suite with case-level hit@k, recall@k and reciprocal-rank measurements, including negative queries. |

## Quick start: interactive UI

Requires **Python 3.11+**. Zero third-party packages.

```bash
git clone https://github.com/ManishaWijerathne/Jira-Researcher.git
cd Jira-Researcher
python app.py
```

Open **http://127.0.0.1:8765** (the server binds to localhost only).

Try searching `VARIABLE_NAME`, `ExprSize`, `Tcl`, or `CDC`. Under **Patch regression planner**, choose `PATCH-DEMO-A` and topic `waiver`. Download the generated **draft JSON** with its expected oracles and evidence references. For an unverified patch association, try `PATCH-DEMO-B`.

The default UI seeds four fictional cases. Resetting is only available for the sample database and **deletes the demo's review drafts**.

## Portable offline mode: use a JSON knowledge pack

Import a local pack into a separate SQLite database:

```bash
python oss_cli.py validate-pack demo_data/synthetic_cases.json
python oss_cli.py --db .local/experiment.sqlite3 init
python oss_cli.py --db .local/experiment.sqlite3 import-pack demo_data/synthetic_cases.json
python oss_cli.py --db .local/experiment.sqlite3 search VARIABLE_NAME
python oss_cli.py --db .local/experiment.sqlite3 plan-patch PATCH-DEMO-A --topic waiver
python oss_cli.py --db .local/experiment.sqlite3 plan-jira DEMO-102
python app.py --db .local/experiment.sqlite3
```

The web UI can display a pre-imported local knowledge pack. The **Reset sandbox** control is disabled for custom databases, and duplicate IDs are rejected rather than overwriting historical case records. See [portable pack format](docs/KNOWLEDGE_PACK.md) for the fields and trust boundaries.

All CLI outputs are JSON, suitable for scripts. Plans include `PROPOSED_NOT_EXECUTED` and independent `observed_test_executions` with evidence classification; **no generated tests are run**.

## Architecture at a glance

```text
                 VALIDATED KNOWLEDGE PACK (OFFLINE)
                                |
            +-------------------+------------------+
            |                                      |
   Investigation identity                   Original evidence
   + source snapshots                      + source provenance
            |                                      |
            +-------------------+------------------+
                                |
                     Reviewed knowledge cards
                      + caveats + active edition
                                |
                 +--------------+---------------+
                 |                              |
          Lexical case search          Exact patch memberships
                 |                              |
                 +--------------+---------------+
                                |
                    Structured test scenarios
                  + independent PV/URT records
                                |
                    Draft plan JSON + trace
```

The index is a **discovery mechanism**, not the authoritative engineering record. Exact identifiers, run provenance, and test outcomes stay in relational SQLite tables. Hypotheses and test suggestions require explicit opt-in to factual search. See [architecture and trust boundaries](docs/ARCHITECTURE.md).

## Reproducible evaluation and tests

```bash
python -m unittest discover -s tests -v
python oss_cli.py --db .local/eval.sqlite3 import-pack demo_data/synthetic_cases.json
python oss_cli.py --db .local/eval.sqlite3 evaluate --k 5
```

The checked-in evaluation contains **nine deliberately small fictional queries**. Its results are useful for catching local retrieval regressions; they are **not a scientific benchmark** and do not demonstrate real-world RAG quality or engineering correctness. GitHub Actions runs unit tests and import/evaluation checks on Python 3.11, 3.12 and 3.13.

## What this project is *not*

- It does not connect to real Jira, Perforce, PV, URT, OpenAI APIs, vector databases or proprietary engineering systems.
- It does not fabricate executable SystemVerilog/Tcl tests or assert that generated scenarios have passed.
- It does not authenticate reviewers or establish enterprise authorization. Single-user local review events are a *demonstration*, not formal engineer sign-off.
- It does not guarantee that a source quote proves a technical claim. Real engineering review is essential.
- A reviewed hypothesis is not a confirmed root cause; a test suggestion is not executed coverage.

## Open-source roadmap and contribution

The goal is a useful, **privacy-aware, auditable test-intelligence toolkit** that developers can adapt to their own authorized workflows. Planned work includes multi-source citations, reviewed claim revisions, human-labeled retrieval evaluation, generic coverage matrices, and template-backed test generation. See [ROADMAP](docs/ROADMAP.md) and [CONTRIBUTING](CONTRIBUTING.md). Bug reports, small improvements and synthetic fixtures are welcome.

The project is licensed under [MIT](LICENSE). Please follow the [Code of Conduct](CODE_OF_CONDUCT.md) and [Security Policy](SECURITY.md). **Do not submit private source artifacts in issues or pull requests.**

---

*Jira Knowledge Lab is an independent, early-stage public demo. It is not affiliated with or endorsed by Atlassian, OpenAI or any commercial EDA vendor. It was developed from general engineering knowledge-management concepts and uses invented case data exclusively.*
