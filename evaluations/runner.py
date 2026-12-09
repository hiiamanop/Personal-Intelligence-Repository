#!/usr/bin/env python3
"""Run retrieval evaluations against the PIR index."""

from __future__ import annotations

import argparse
import json
import statistics
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from server.config import Settings
from server.db import Database
from server.retrieval import Retriever

DATASET = Path(__file__).resolve().parent / "datasets" / "golden_tasks.jsonl"


def load_tasks(path: Path) -> list[dict[str, Any]]:
    tasks = []
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line:
                tasks.append(json.loads(line))
    return tasks


def evaluate_task(
    retriever: Retriever,
    task: dict[str, Any],
    limit: int,
    rerank: bool,
) -> dict[str, Any]:
    expected = set(task["expected"])
    hits = retriever.search(
        task["query"],
        limit=limit,
        fallback=False,
        rerank=rerank,
    )
    returned = [hit.id for hit in hits]
    relevant = [record_id for record_id in returned if record_id in expected]
    first_rank = next(
        (index + 1 for index, record_id in enumerate(returned) if record_id in expected),
        None,
    )
    recall = len(relevant) / len(expected) if expected else 0.0
    precision = len(relevant) / len(returned) if returned else 0.0
    reciprocal_rank = 1.0 / first_rank if first_rank else 0.0
    context_chars = sum(len(hit.content) for hit in hits)

    return {
        "id": task["id"],
        "intent": task.get("intent"),
        "query": task["query"],
        "expected": sorted(expected),
        "returned": returned,
        "relevant": relevant,
        "hit": bool(relevant),
        "recall": round(recall, 4),
        "precision": round(precision, 4),
        "reciprocal_rank": round(reciprocal_rank, 4),
        "context_chars": context_chars,
    }


def summarize(results: list[dict[str, Any]]) -> dict[str, float]:
    count = len(results)
    if not count:
        return {
            "tasks": 0,
            "hit_rate": 0.0,
            "recall_at_k": 0.0,
            "precision_at_k": 0.0,
            "mrr": 0.0,
            "avg_context_chars": 0.0,
        }
    return {
        "tasks": count,
        "hit_rate": round(sum(1 for item in results if item["hit"]) / count, 4),
        "recall_at_k": round(statistics.mean(item["recall"] for item in results), 4),
        "precision_at_k": round(statistics.mean(item["precision"] for item in results), 4),
        "mrr": round(statistics.mean(item["reciprocal_rank"] for item in results), 4),
        "avg_context_chars": round(statistics.mean(item["context_chars"] for item in results), 2),
    }


def run_evaluation(
    retriever: Retriever,
    tasks: list[dict[str, Any]],
    limit: int,
    rerank: bool,
    label: str,
    dataset: str = "golden_tasks.jsonl",
) -> dict[str, Any]:
    results = [evaluate_task(retriever, task, limit, rerank) for task in tasks]
    return {
        "label": label,
        "config": {
            "limit": limit,
            "rerank": rerank,
            "dataset": dataset,
        },
        "metrics": summarize(results),
        "tasks": results,
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Evaluate PIR retrieval")
    parser.add_argument("--dataset", type=Path, default=DATASET)
    parser.add_argument("--db", type=Path, default=None)
    parser.add_argument("--limit", type=int, default=5)
    parser.add_argument("--rerank", action="store_true")
    parser.add_argument("--label", default="retrieval")
    parser.add_argument("--output", type=Path, default=None)
    args = parser.parse_args()

    settings = Settings()
    db_path = args.db or settings.db_path
    database = Database(db_path)
    if not db_path.exists():
        print(f"database not found: {db_path}")
        return 2

    tasks = load_tasks(args.dataset)
    report = run_evaluation(
        Retriever(database),
        tasks,
        args.limit,
        args.rerank,
        args.label,
        dataset=args.dataset.name,
    )

    print(json.dumps(report["metrics"], indent=2))
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(f"report written to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
