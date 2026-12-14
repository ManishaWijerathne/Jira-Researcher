"""Validate and import portable, local engineering knowledge packs.

A portable pack is a strict JSON document with a ``cases`` list. It deliberately
contains no remote connectors, credentials, proprietary assumptions, or LLM calls.
Validation proves referential integrity and input shape, **not** engineering truth.
"""
from __future__ import annotations

import json
import re
import sqlite3
from pathlib import Path
from typing import Any

import knowledge

MAX_PACK_BYTES = 8_000_000
MAX_CASES = 1000
IDENTIFIER = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:/-]{0,127}$")
KNOWLEDGE_CLASSES = {"verified_fact", "confirmed_conclusion", "reviewed_hypothesis", "test_suggestion"}


class PackValidationError(ValueError):
    """Pack shape or references are invalid; never embed raw source quotes in messages."""


def _object(value: Any, path: str) -> dict:
    if not isinstance(value, dict):
        raise PackValidationError(f"{path}: expected object")
    return value


def _array(value: Any, path: str) -> list:
    if not isinstance(value, list):
        raise PackValidationError(f"{path}: expected list")
    return value


def _string(item: dict, key: str, path: str, *, limit: int = 50_000) -> str:
    value = item.get(key)
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise PackValidationError(f"{path}.{key}: required nonempty text (max {limit} characters)")
    return value


def _id(item: dict, key: str, path: str) -> str:
    value = _string(item, key, path, limit=128)
    if not IDENTIFIER.fullmatch(value):
        raise PackValidationError(f"{path}.{key}: invalid identifier format")
    return value


def _bool(item: dict, key: str, path: str) -> bool:
    if type(item.get(key)) is not bool:
        raise PackValidationError(f"{path}.{key}: expected boolean")
    return item[key]


def _records(item: dict, key: str, path: str) -> list[dict]:
    return [_object(x, f"{path}.{key}[{i}]") for i, x in enumerate(_array(item.get(key), f"{path}.{key}"))]


def _unique(value: str, seen: set[str], path: str) -> None:
    if value in seen:
        raise PackValidationError(f"{path}: duplicate identifier")
    seen.add(value)


def validate_pack(data: Any) -> dict[str, int]:
    """Check all identities, edges and provenance before attempting database writes."""
    root = _object(data, "pack")
    cases = _array(root.get("cases"), "pack.cases")
    if not 1 <= len(cases) <= MAX_CASES:
        raise PackValidationError("pack.cases: expected 1 to 1000 cases")
    global_sets = {key: set() for key in ("issue", "run", "evidence", "claim", "scenario", "execution")}
    totals = {"cases": len(cases), "evidence": 0, "claims": 0, "scenarios": 0, "executions": 0}
    for index, entry in enumerate(cases):
        c = _object(entry, f"cases[{index}]")
        path = f"cases[{index}]"
        _unique(_id(c, "issue_key", path), global_sets["issue"], path)
        _unique(_id(c, "run_key", path), global_sets["run"], path)
        _string(c, "title", path, limit=512)
        _string(c, "overview", path, limit=4000)
        _string(c, "article", path, limit=100_000)
        _string(c, "snapshot_sha", path, limit=256)
        _object(c.get("raw_report"), path + ".raw_report")
        evidence_ids, claim_ids = set(), set()
        for i, e in enumerate(_records(c, "evidence", path)):
            p = f"{path}.evidence[{i}]"
            key = _id(e, "id", p)
            _unique(key, global_sets["evidence"], p)
            evidence_ids.add(key)
            for field in ("type", "origin", "label", "quote", "evidence_level"):
                _string(e, field, p)
            totals["evidence"] += 1
        for i, claim in enumerate(_records(c, "claims", path)):
            p = f"{path}.claims[{i}]"
            key = _id(claim, "id", p)
            _unique(key, global_sets["claim"], p)
            claim_ids.add(key)
            for field in ("topic", "statement"):
                _string(claim, field, p)
            if claim.get("class") not in KNOWLEDGE_CLASSES:
                raise PackValidationError(f"{p}.class: unknown knowledge class")
            if not isinstance(claim.get("caveat"), str):
                raise PackValidationError(f"{p}.caveat: expected text")
            if _id(claim, "evidence_id", p) not in evidence_ids:
                raise PackValidationError(f"{p}.evidence_id: missing evidence in this case")
            totals["claims"] += 1
        memberships = set()
        for i, m in enumerate(_records(c, "patch_memberships", path)):
            p = f"{path}.patch_memberships[{i}]"
            unique = (_id(m, "patch", p), _id(m, "change", p))
            if unique in memberships:
                raise PackValidationError(f"{p}: duplicate membership")
            memberships.add(unique)
            _string(m, "source", p)
            _bool(m, "verified", p)
        for i, e in enumerate(_records(c, "test_executions", path)):
            p = f"{path}.test_executions[{i}]"
            _unique(_id(e, "id", p), global_sets["execution"], p)
            for field in ("test_id", "build", "outcome", "provenance"):
                _string(e, field, p)
            _bool(e, "direct_log_verified", p)
            if _id(e, "evidence_id", p) not in evidence_ids:
                raise PackValidationError(f"{p}.evidence_id: missing evidence in this case")
            totals["executions"] += 1
        for i, s in enumerate(_records(c, "scenarios", path)):
            p = f"{path}.scenarios[{i}]"
            _unique(_id(s, "id", p), global_sets["scenario"], p)
            for field in ("title", "condition", "oracle", "rationale"):
                _string(s, field, p)
            if _id(s, "claim_id", p) not in claim_ids:
                raise PackValidationError(f"{p}.claim_id: missing claim in this case")
            totals["scenarios"] += 1
    return totals


def load_pack(path: str | Path) -> dict:
    file = Path(path)
    if file.stat().st_size > MAX_PACK_BYTES:
        raise PackValidationError("pack: file exceeds 8 MB local import limit")
    try:
        value = json.loads(file.read_text(encoding="utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as err:
        raise PackValidationError("pack: expected valid UTF-8 strict JSON") from err
    validate_pack(value)
    return value


def import_pack(pack: dict, db: str | Path) -> dict[str, int]:
    """Append complete packs transactionally; never replace existing case editions."""
    totals = validate_pack(pack)
    knowledge.initialize(db, seed_demo=False)
    with knowledge.connect(db) as cx:
        existing = {row[0] for row in cx.execute("SELECT issue_key FROM cases")}
        incoming = {c["issue_key"] for c in pack["cases"]}
        if existing & incoming:
            raise PackValidationError("import: issue key already exists; refusing replacement")
        # Prevent cross-case identity collisions with earlier imports (global PKs).
        keys = {
            "run": ("runs", "run_key", {c["run_key"] for c in pack["cases"]}),
            "evidence": ("evidence", "evidence_id", {e["id"] for c in pack["cases"] for e in c["evidence"]}),
            "claim": ("claims", "claim_id", {c0["id"] for c in pack["cases"] for c0 in c["claims"]}),
            "scenario": ("scenarios", "scenario_id", {s["id"] for c in pack["cases"] for s in c["scenarios"]}),
            "execution": ("test_executions", "execution_id", {e["id"] for c in pack["cases"] for e in c["test_executions"]}),
        }
        for table, col, incoming_ids in keys.values():
            if incoming_ids and any(row[0] in incoming_ids for row in cx.execute(f"SELECT {col} FROM {table}")):
                raise PackValidationError("import: an identifier already exists; refusing replacement")
        for c in pack["cases"]:
            issue = c["issue_key"]
            cx.execute("INSERT INTO cases(issue_key,title,overview,article) VALUES(?,?,?,?)", (issue,c["title"],c["overview"],c["article"]))
            cx.execute("INSERT INTO runs VALUES(?,?,?,?)", (c["run_key"],issue,c["snapshot_sha"],json.dumps(c["raw_report"],sort_keys=True)))
            for e in c["evidence"]:
                cx.execute("INSERT INTO evidence VALUES(?,?,?,?,?,?,?)",(e["id"],issue,e["type"],e["origin"],e["label"],e["quote"],e["evidence_level"]))
            for f in c["claims"]:
                cx.execute("INSERT INTO claims(claim_id,issue_key,topic,statement,knowledge_class,caveat,evidence_id) VALUES(?,?,?,?,?,?,?)",(f["id"],issue,f["topic"],f["statement"],f["class"],f["caveat"],f["evidence_id"]))
                cx.execute("INSERT INTO cards VALUES(?,?,?,?,?)", ("CARD-"+f["id"],issue,f["topic"],f["statement"],f["id"]))
            for m in c["patch_memberships"]:
                cx.execute("INSERT INTO memberships VALUES(?,?,?,?,?)",(m["patch"],issue,m["change"],m["source"],int(m["verified"])))
            for e in c["test_executions"]:
                cx.execute("INSERT INTO test_executions VALUES(?,?,?,?,?,?,?,?)",(e["id"],issue,e["test_id"],e["build"],e["outcome"],e["provenance"],int(e["direct_log_verified"]),e["evidence_id"]))
            for s in c["scenarios"]:
                cx.execute("INSERT INTO scenarios(scenario_id,issue_key,title,condition,oracle,rationale,claim_id) VALUES(?,?,?,?,?,?,?)",(s["id"],issue,s["title"],s["condition"],s["oracle"],s["rationale"],s["claim_id"]))
    return totals
