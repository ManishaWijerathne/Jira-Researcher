# Architecture and trust boundaries

The project is a **dependency-free, offline reference implementation** of traceable engineering knowledge reuse, not a production Jira integration.

```mermaid
flowchart TD
  A[Validated local knowledge pack] --> B[(SQLite: immutable runs and evidence)]
  B --> C[Curated claims and provenance]
  C --> D[Searchable technical cards]
  D --> E[Offline lexical retrieval]
  C --> F[Exact patch membership]
  F --> G[Deterministic candidate test planner]
  E --> G
  B --> H[PV/URT observations with origin]
  H --> G
  G --> I[Draft plan JSON: conditions, oracle, trace]
```

## Storage responsibilities

| Records | Purpose | Trust boundary |
| --- | --- | --- |
| `runs`, `evidence` | Preserve imported snapshot identity and source quotation | Import validator checks shape, not technical truth |
| `claims`, `cards`, `cases` | Searchable statements, readable article and caveat | Demo fixtures are synthetic; approval labels are illustrative |
| `memberships` | Patch/change association | `verified=true` denotes a declared exact manifest relation, not automatically a proven real deployment |
| `test_executions` | Individual observed runs, builds, outcomes and source | `jira_reported` is **not** a directly inspected test log |
| `scenarios` | Conditions and expected oracles for proposed tests | Every generated test is `PROPOSED_NOT_EXECUTED` |
| `review_events` | Append-only local review drafts | Any new decision deactivates the currently published demo edition |

## The two workflows

**Patch plan**: start with exact `memberships` for the specified patch; exclude unverified associations; filter by topic; join approved statement cards and related candidate scenarios; preserve case/evidence references; list historical test observations separately. **Never infer patch inclusion from semantic similarity.**

**Single Jira**: locate the selected active case and its relevant reviewed claims; fetch candidate scenario specifications; attach caveats, source origin and actual test observations; emit a plan ready for engineering review. This is a *draft test specification*, not executable SystemVerilog or a statement that a test was run.

## Evaluation

`python oss_cli.py --db .local/ci.sqlite3 evaluate` uses `demo_data/retrieval_eval.json` to check top-k **distinct case** matches, including negative queries and hypotheses opt-in. Its small synthetic corpus is a regression smoke check; results are not evidence of general-world retrieval accuracy. Retrieval hit rate is not the same as engineering correctness or generated test quality.

## Deliberately limited

- The default UI has only fictional records. The portable importer accepts user-provided local JSON but does not verify approval, source authorization, review identities or correct engineering conclusions.
- The server binds to localhost, has no login and must **never** be exposed beyond a single-user trusted workstation.
- There is no enterprise access control, review signoff or independently validated publication workflow. The `active` flag demonstrates revocation, not secure multiuser policy enforcement.
- Current links are one evidence record per claim. Future production designs should support multiple citations, reviewed finding revisions, and explicit case-edition activation.
- No Postgres, vector database, LLM, customer data, real Jira, P4, URT, PV or command execution is bundled.

## Why this design

Test planning needs precise identities, versions, evidence classifications and expected oracles. Indexing narrative articles alone loses those relationships. Here, **retrieval finds reviewed claims; structured records provide test and patch facts; the generator produces traceable proposals**. This separation is testable offline, while leaving production adapters and privacy rules for future, separately reviewed work.
