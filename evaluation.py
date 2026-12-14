"""Offline, reproducible retrieval checks over reviewed synthetic case expectations.

These metrics measure whether a *case* appears in a list of search hits. They do
NOT measure engineering correctness, LLM groundedness, or human relevance.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import knowledge

EVALUATION = Path(__file__).parent / "demo_data" / "retrieval_eval.json"


def evaluate(data: dict[str, Any], *, db: str | Path = knowledge.DEFAULT_DB, k: int = 5) -> dict[str, Any]:
    if not isinstance(data, dict) or not isinstance(data.get("queries"), list):
        raise ValueError("Evaluation must contain a queries list")
    if not 1 <= k <= 40:
        raise ValueError("k must be between 1 and 40")
    per_query = []
    for i, query in enumerate(data["queries"]):
        if not isinstance(query, dict) or not isinstance(query.get("query"), str):
            raise ValueError(f"Invalid evaluation query at index {i}")
        expected = query.get("expected_cases")
        if not isinstance(expected, list) or not all(isinstance(x, str) for x in expected):
            raise ValueError(f"Invalid expected_cases at index {i}")
        hits = knowledge.search(query["query"], include_leads=bool(query.get("include_leads", False)), db=db)
        # Evaluate distinct cases. Multiple cards for the same Jira must not
        # displace relevant *other* Jiras from the top-k case results.
        found = list(dict.fromkeys(hit["issue_key"] for hit in hits))[:k]
        matched = sorted(set(found) & set(expected))
        rank = next((idx + 1 for idx, case in enumerate(found) if case in expected), None)
        is_negative = len(expected) == 0
        success = not found if is_negative else bool(matched)
        per_query.append({"query": query["query"], "expected_cases": expected, "retrieved_cases": found,
                          "matched_cases": matched, "hit_at_k": success,
                          "recall_at_k": (1.0 if success else 0.0) if is_negative else len(matched) / len(set(expected)),
                          "reciprocal_rank": (1.0 if success else 0.0) if is_negative else (1 / rank if rank is not None else 0.0)})
    n = len(per_query)
    return {"label": "SYNTHETIC OFFLINE RETRIEVAL CHECK; NOT A PRODUCTION BENCHMARK", "k": k,
            "query_count": n,
            "hit_rate_at_k": sum(x["hit_at_k"] for x in per_query) / n if n else 0.0,
            "mean_recall_at_k": sum(x["recall_at_k"] for x in per_query) / n if n else 0.0,
            "mrr_at_k": sum(x["reciprocal_rank"] for x in per_query) / n if n else 0.0,
            "results": per_query}


def evaluate_file(path: str | Path = EVALUATION, *, db: str | Path = knowledge.DEFAULT_DB, k: int = 5) -> dict[str, Any]:
    return evaluate(json.loads(Path(path).read_text(encoding="utf-8")), db=db, k=k)
