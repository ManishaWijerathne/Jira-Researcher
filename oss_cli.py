"""Portable offline CLI. Python 3.11+, no dependencies, no network access.

Examples:
  python oss_cli.py --db .local/work.sqlite3 init
  python oss_cli.py --db .local/work.sqlite3 import-pack demo_data/synthetic_cases.json
  python oss_cli.py --db .local/work.sqlite3 search VARIABLE_NAME
  python oss_cli.py --db .local/work.sqlite3 plan-patch PATCH-DEMO-A --topic waiver
  python oss_cli.py --db .local/work.sqlite3 evaluate
"""
from __future__ import annotations

import argparse
import json
import sqlite3
import sys
from pathlib import Path

import evaluation
import knowledge
from pack_import import PackValidationError, import_pack, load_pack, validate_pack


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Offline evidence-backed Jira knowledge demo (no remote connections)")
    parser.add_argument("--db", type=Path, default=knowledge.DEFAULT_DB, help="SQLite file; use a private local directory")
    commands = parser.add_subparsers(dest="command", required=True)
    init = commands.add_parser("init", help="Initialize empty schema (or optional fictional demo)")
    init.add_argument("--demo", action="store_true", help="Seed the four fictional cases")
    check = commands.add_parser("validate-pack", help="Check JSON pack shape and referential integrity")
    check.add_argument("path", type=Path)
    importer = commands.add_parser("import-pack", help="Append validated pack atomically; no overwrites")
    importer.add_argument("path", type=Path)
    search = commands.add_parser("search", help="Lexical search over active reviewed knowledge")
    search.add_argument("query")
    search.add_argument("--include-leads", action="store_true")
    patch = commands.add_parser("plan-patch", help="Produce evidence-backed, unexecuted test specs")
    patch.add_argument("patch")
    patch.add_argument("--topic", default="waiver")
    patch.add_argument("--include-leads", action="store_true")
    jira = commands.add_parser("plan-jira", help="Draft test specs for an existing knowledge case")
    jira.add_argument("issue_key")
    jira.add_argument("--include-leads", action="store_true")
    ev = commands.add_parser("evaluate", help="Run local case-level retrieval regression")
    ev.add_argument("--suite", type=Path, default=evaluation.EVALUATION)
    ev.add_argument("--k", type=int, default=5)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        if args.command == "validate-pack":
            data = load_pack(args.path)
            result = {"valid": True, "counts": validate_pack(data)}
        elif args.command == "init":
            knowledge.initialize(args.db, seed_demo=args.demo)
            result = {"initialized": True, "seed_demo": args.demo, "db": str(args.db)}
        elif args.command == "import-pack":
            result = {"imported": import_pack(load_pack(args.path), args.db)}
        elif args.command == "search":
            result = knowledge.search(args.query, db=args.db, include_leads=args.include_leads)
        elif args.command == "plan-patch":
            result = knowledge.plan_patch(args.patch, args.topic, db=args.db, include_leads=args.include_leads)
        elif args.command == "plan-jira":
            result = knowledge.plan_jira(args.issue_key, db=args.db, include_leads=args.include_leads)
        elif args.command == "evaluate":
            result = evaluation.evaluate_file(args.suite, db=args.db, k=args.k)
        else:
            return 2
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0
    except (PackValidationError, ValueError, sqlite3.Error, OSError) as exc:
        # Do not echo raw payload or evidence to stderr.
        print(f"Error ({type(exc).__name__}): {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
