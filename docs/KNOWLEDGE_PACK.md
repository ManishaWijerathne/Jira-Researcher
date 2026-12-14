# Portable knowledge-pack JSON format (v0)

Use this format when experimenting with **fictional, public, or explicitly authorized local data**. Files are read locally and **not uploaded by the demo**. Never commit confidential Jira exports, credentials, customer RTL, or proprietary logs to a public repository.

The full canonical example is [`demo_data/synthetic_cases.json`](../demo_data/synthetic_cases.json). Validation and import are offline:

```bash
python oss_cli.py validate-pack demo_data/synthetic_cases.json
python oss_cli.py --db .local/team-experiment.sqlite3 init
python oss_cli.py --db .local/team-experiment.sqlite3 import-pack demo_data/synthetic_cases.json
python oss_cli.py --db .local/team-experiment.sqlite3 search VARIABLE_NAME
python app.py --db .local/team-experiment.sqlite3 --port 8765
```

**Top-level:** `{"cases": [<case>, ...]}` (at least one case, at most 1,000, maximum 8 MB on CLI import).

Each case must contain the following fields; see the example fixture for representative values:

| Field | Type / meaning |
| --- | --- |
| `issue_key`, `run_key`, `snapshot_sha` | Nonempty source/run identifiers; run keys globally unique |
| `title`, `overview`, `article` | Human-readable text; `article` can have multiple Markdown sections |
| `raw_report` | JSON object, frozen reference record (not necessarily a complete real investigation) |
| `evidence[]` | `id`, `type`, `origin`, `label`, `quote`, `evidence_level` |
| `claims[]` | `id`, `topic`, `statement`, `class`, `caveat`, `evidence_id` |
| `patch_memberships[]` | `patch`, `change`, `source`, boolean `verified` |
| `test_executions[]` | `id`, `test_id`, `build`, `outcome`, `provenance`, boolean `direct_log_verified`, `evidence_id` |
| `scenarios[]` | `id`, `title`, `condition`, `oracle`, `rationale`, `claim_id` |

`class` must be `verified_fact`, `confirmed_conclusion`, `reviewed_hypothesis`, or `test_suggestion`. The classifier is a **data label**, not a machine-certified truth guarantee. Uncertain leads and suggestions are excluded from factual search by default; opt in with `--include-leads`.

## Referential integrity

- Evidence, claim, scenario, test-execution, case and run IDs are unique within the pack. A scenario must refer to a claim *in its own case*. Each claim and test execution must refer to evidence *in its own case*.
- Patch membership is an exact declared relation. `verified=false` is surfaced separately and **never silently used to include a Jira in the patch's generated plan**.
- Strict booleans are required: `true`/`false` in JSON, not strings such as `"true"`.
- Re-importing an issue or colliding with an existing source ID is refused. Writes are transactional, and an invalid pack is rejected before any data insertion.
- The importer does not fetch source URLs, execute Tcl, call models, or assert that review notes are authentic. Existing imported case records cannot be overwritten by another pack.

## Future interop

The public schema intentionally stays simple for reproducibility. A production adapter would map real investigator `run_key`, revision IDs, reviewer-signed claim revisions, source ACLs and typed test executions onto these concepts. Those source-specific adapters are **not included** and must be designed with authorization and migrations before use.
