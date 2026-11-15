"""Run the public 100-question benchmark through the same live path as /api/full.

Each question gets a fresh scratch FAQ. The persistent FAQ and Data v4 stay read-only.
Expected answers never enter Runtime or its prompts.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
import time

LAB = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LAB))
from jev_faq_lab_server import Runtime  # noqa: E402


def compact(payload: dict) -> dict:
    context = payload.get("source_context") or {}
    return {key: payload.get(key) for key in (
        "answer", "route", "intent", "jev_called", "faq_path", "source_status",
        "source_relevance", "source_recovery_by_code", "feature_coverage",
        "selected_source_ids", "citations", "source_error", "writer", "faq_save"
    )} | {"source_context": context}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--start", type=int, default=1)
    parser.add_argument("--end", type=int, default=100)
    parser.add_argument("--ids", help="Comma-separated case IDs; overrides start/end")
    parser.add_argument("--output", type=Path, default=LAB / "benchmark" / "consultation_100_live_20261014.jsonl")
    args = parser.parse_args()
    cases = json.loads((LAB / "benchmark" / "consultation_100_cases.json").read_text(encoding="utf-8"))["cases"]
    assert len(cases) == 100 and [int(c["id"]) for c in cases] == list(range(1, 101))
    chosen = {int(value.strip()) for value in args.ids.split(',')} if args.ids else None
    runtime = Runtime()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("a", encoding="utf-8") as stream:
        for case in cases:
            index = int(case["id"])
            if (index not in chosen if chosen is not None
                    else not args.start <= index <= args.end):
                continue
            started = time.perf_counter()
            try:
                result = compact(runtime.full_without_faq(case["question"]))
                result["error"] = None
            except Exception as exc:
                result = {"error": type(exc).__name__}
            finally:
                runtime.reset()
            result.update(id=case["id"], topic=case["topic"], question=case["question"],
                          seconds=round(time.perf_counter() - started, 2))
            stream.write(json.dumps(result, ensure_ascii=False) + "\n")
            stream.flush()
            print(f'{index:03d}/100 {result.get("route", "ERROR")} {result["seconds"]:.2f}s', flush=True)


if __name__ == "__main__":
    main()
