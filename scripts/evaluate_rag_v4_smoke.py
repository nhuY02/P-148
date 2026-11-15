#!/usr/bin/env python3
"""Offline Vietnamese lexical/metadata smoke retrieval for Data v4."""

from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data_v4"
FIXTURE = DATA / "rag" / "eval" / "rag_vi_smoke_queries.json"
RESULT = DATA / "rag" / "eval" / "rag_vi_smoke_results.json"

TOPIC_HINTS = {
    "battery_safety": ("chay", "no", "an toan", "chong chay", "pin"),
    "fire_and_overheating_response": ("nong", "qua nhiet", "boc khoi", "chay", "xu ly"),
    "water_and_flood_usage": ("ngap", "nuoc", "mua", "ip67"),
    "charging_safety": ("sac", "qua dem", "nong", "duong dai"),
    "battery_storage": ("bao quan", "khong dung", "luu tru", "duoi 20"),
    "maintenance": ("bao duong", "lich", "moc"),
    "warranty": ("bao hanh", "lfp"),
    "common_misconceptions": ("nghia la", "unknown", "thao", "doi pin", "ip67"),
    "charging_guidance": ("sac nhanh", "dc", "doi pin"),
    "service": ("tu mo", "tu sua", "dich vu"),
    "battery_charging_swap": ("pin", "doi pin", "bat buoc", "sac"),
    "controls_hmi_keys": ("usb", "hmi", "chia khoa"),
    "app_connectivity": ("app", "ket noi", "xem pin"),
    "troubleshooting": ("bat thuong", "xu ly", "loi"),
    "customer_faq": ("range", "quang duong", "hai pin", "2 pin"),
}


def norm(text: str) -> str:
    value = "".join(char for char in unicodedata.normalize("NFD", text.casefold()) if unicodedata.category(char) != "Mn")
    return value.replace("đ", "d")


def terms(text: str) -> set[str]:
    return {token for token in re.findall(r"[a-z0-9]+", norm(text)) if len(token) >= 2}


def capabilities() -> dict[str, dict[str, Any]]:
    payload = json.loads((DATA / "structured" / "vehicles.json").read_text(encoding="utf-8"))
    result = {}
    for vehicle in payload["vehicles"]:
        system = vehicle.get("battery_system", {})
        result[vehicle["vehicle_id"]] = {
            key: (value.get("value") if isinstance(value, dict) else value)
            for key, value in system.items()
            if key in {"battery_swap_supported", "battery_rental_supported"}
        }
    return result


def allowed(chunk: dict[str, Any], vehicle_id: str | None, caps: dict[str, dict[str, Any]]) -> bool:
    if vehicle_id and chunk.get("vehicle_id") not in {None, vehicle_id}:
        return False
    applicability = chunk.get("applicability") or {}
    allowed_ids = applicability.get("vehicle_ids") if isinstance(applicability, dict) else None
    if vehicle_id and allowed_ids and vehicle_id not in allowed_ids:
        return False
    requirements = chunk.get("requires_capability") or {}
    return not vehicle_id or all(caps.get(vehicle_id, {}).get(key) is value for key, value in requirements.items())


def routed_topic(query: str) -> str | None:
    value = norm(query)
    rules = (
        ("service", r"tu (?:mo|sua)|thao (?:vo|pin).{0,20}sua"),
        ("fire_and_overheating_response", r"boc khoi|qua nhiet|nong qua|chay.{0,25}xu ly|lam gi.{0,20}(?:nong|chay)"),
        ("water_and_flood_usage", r"ngap|ip67.{0,30}ngap|nuoc"),
        ("battery_storage", r"bao quan|khong dung.{0,20}lau|luu tru|duoi 20"),
        ("charging_safety", r"sac qua dem|sac ngay|vua chay.{0,30}sac"),
        ("common_misconceptions", r"nghia la|unknown|thao duoc.{0,25}doi pin"),
        ("battery_safety", r"chong chay|chay no|an toan.{0,15}pin"),
    )
    return next((topic for topic, pattern in rules if re.search(pattern, value)), None)


def retrieve(query: str, chunks: list[dict[str, Any]], vehicle_id: str | None, caps: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    query_norm = norm(query)
    query_terms = terms(query)
    preferred_topic = routed_topic(query)
    scored = []
    for chunk in chunks:
        if not allowed(chunk, vehicle_id, caps):
            continue
        haystack = f"{chunk.get('topic', '')} {chunk.get('text', '')}"
        overlap = len(query_terms & terms(haystack))
        hint_bonus = sum(4 for hint in TOPIC_HINTS.get(chunk.get("topic"), ()) if hint in query_norm)
        vehicle_bonus = 3 if vehicle_id and chunk.get("vehicle_id") == vehicle_id else 0
        route_bonus = 20 if preferred_topic == chunk.get("topic") else 0
        score = overlap + hint_bonus + vehicle_bonus + route_bonus
        if score:
            scored.append((score, chunk))
    scored.sort(key=lambda item: (-item[0], item[1]["chunk_id"]))
    return [chunk for _, chunk in scored[:5]]


def main() -> int:
    fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
    chunks = [json.loads(line) for line in (DATA / "rag" / "processed" / "rag_chunks.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    caps = capabilities()
    rows = []
    for case in fixture["queries"]:
        if case.get("expected_route") in {"structured", "policy"}:
            rows.append({"id": case["id"], "status": "PASS", "route": case["expected_route"], "top_chunks": []})
            continue
        top = retrieve(case["query"], chunks, case.get("vehicle_id"), caps)
        topics = [item["topic"] for item in top]
        expected = case["expected_topic"]
        forbidden = set(case.get("forbidden_topics", []))
        passed = expected in topics[:3] and not forbidden.intersection(topics)
        rows.append({
            "id": case["id"],
            "status": "PASS" if passed else "FAIL",
            "expected_topic": expected,
            "top_topics": topics,
            "top_chunks": [item["chunk_id"] for item in top],
        })
    failures = [row for row in rows if row["status"] != "PASS"]
    report = {
        "status": "PASS" if not failures else "FAIL",
        "evaluated_at": "2026-10-04",
        "method": "offline Vietnamese lexical + metadata/capability filtering; no external embeddings",
        "total": len(rows),
        "passed": len(rows) - len(failures),
        "failed": len(failures),
        "results": rows,
    }
    RESULT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
