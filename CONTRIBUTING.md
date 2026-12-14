# Contributing

Thanks for considering a contribution. The project is early-stage and aims to make engineering test intelligence more traceable and reproducible.

## Good first contributions

Consider [the roadmap](docs/ROADMAP.md): validation error messages, portable packs, retrieval evaluation, documentation, unit tests or usability. Open an issue describing the scope before major architecture work.

## Local workflow

```bash
python -m unittest discover -s tests -v
python oss_cli.py validate-pack demo_data/synthetic_cases.json
python oss_cli.py --db .local/dev.sqlite3 import-pack demo_data/synthetic_cases.json
python oss_cli.py --db .local/dev.sqlite3 evaluate
```

Use Python 3.11+. Runtime code deliberately uses the standard library only. Prefer small PRs, document intended behavior, and add regression tests for failures.

## Evidence and test-plan standards

- Include no private Jira keys, logs, customer RTL, internal server URLs, real credentials or unreleased product information. Synthetic fixtures only unless data is explicitly public and appropriately licensed.
- Never promote a quoted source statement into an independently verified engineering conclusion. Keep the **origin**, **caveat**, and **source reference**.
- Patch membership must be backed by an explicit manifest relationship. Do not infer it from text similarity.
- Proposed testcases are marked *not executed*; their expected oracles must be explainable.
- Search/evaluation changes must include labeled expected cases; do not tune evaluation labels merely to make a metric improve.
- Report security concerns privately according to [SECURITY.md](SECURITY.md), not as public issues.

## PR checklist

- [ ] No confidential material or secrets in code, logs, examples, screenshots or commit history.
- [ ] Local tests pass on Python 3.11+.
- [ ] Source provenance and uncertainty are preserved.
- [ ] Behavior and limitations documented.
- [ ] User-visible features have a small reproduction example.

By participating, you agree to follow the [Code of Conduct](CODE_OF_CONDUCT.md). The project is distributed under the MIT license.
