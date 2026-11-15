"""Local lexical & metadata RAG retriever over Data v4 policy & safety documents."""

from __future__ import annotations

import json
import re
import unicodedata
from functools import lru_cache
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data_v4"

TOPIC_HINTS = {
    "battery_safety": ("chay", "no", "an toan", "chong chay", "pin", "nong", "qua nhiet"),
    "fire_and_overheating_response": ("nong", "qua nhiet", "boc khoi", "chay", "xu ly"),
    "water_and_flood_usage": ("ngap", "nuoc", "mua", "ip67", "loi nuoc", "chong nuoc"),
    "charging_safety": ("sac", "qua dem", "nong", "duong dai", "ngay"),
    "battery_storage": ("bao quan", "khong dung", "luu tru", "duoi 20"),
    "maintenance": ("bao duong", "lich", "moc"),
    "warranty": ("bao hanh", "lfp"),
    "common_misconceptions": ("nghia la", "unknown", "thao", "doi pin", "ip67", "chong chay"),
    "charging_guidance": ("sac nhanh", "dc", "doi pin"),
    "service": ("tu mo", "tu sua", "dich vu"),
    "battery_charging_swap": ("pin", "doi pin", "bat buoc", "sac"),
    "controls_hmi_keys": ("usb", "hmi", "chia khoa"),
    "app_connectivity": ("app", "ket noi", "xem pin"),
    "troubleshooting": ("bat thuong", "xu ly", "loi"),
    "customer_faq": ("range", "quang duong", "hai pin", "2 pin"),
}


def _norm(text: str) -> str:
    value = "".join(
        char for char in unicodedata.normalize("NFD", text.casefold()) if unicodedata.category(char) != "Mn"
    )
    return value.replace("đ", "d")


def _terms(text: str) -> set[str]:
    return {token for token in re.findall(r"[a-z0-9]+", _norm(text)) if len(token) >= 2}


@lru_cache
def _capabilities() -> dict[str, dict[str, Any]]:
    path = DATA / "structured" / "vehicles.json"
    if not path.exists():
        return {}
    payload = json.loads(path.read_text(encoding="utf-8"))
    result = {}
    for vehicle in payload.get("vehicles", []):
        system = vehicle.get("battery_system", {})
        result[vehicle["vehicle_id"]] = {
            key: (value.get("value") if isinstance(value, dict) else value)
            for key, value in system.items()
            if key in {"battery_swap_supported", "battery_rental_supported"}
        }
    return result


@lru_cache
def _rag_chunks() -> list[dict[str, Any]]:
    path = DATA / "rag" / "processed" / "rag_chunks.jsonl"
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _allowed(chunk: dict[str, Any], vehicle_id: str | None, caps: dict[str, dict[str, Any]]) -> bool:
    if vehicle_id and chunk.get("vehicle_id") not in {None, vehicle_id}:
        return False
    applicability = chunk.get("applicability") or {}
    allowed_ids = applicability.get("vehicle_ids") if isinstance(applicability, dict) else None
    if vehicle_id and allowed_ids and vehicle_id not in allowed_ids:
        return False
    requirements = chunk.get("requires_capability") or {}
    return not vehicle_id or all(caps.get(vehicle_id, {}).get(key) is value for key, value in requirements.items())


def _routed_topic(query: str) -> str | None:
    value = _norm(query)
    rules = (
        ("service", r"tu (?:mo|sua)|thao (?:vo|pin).{0,20}sua"),
        ("fire_and_overheating_response", r"boc khoi|qua nhiet|nong qua|chay.{0,25}xu ly|lam gi.{0,20}(?:nong|chay)"),
        ("water_and_flood_usage", r"ngap|ip67.{0,30}ngap|nuoc|loi nuoc|chong nuoc"),
        ("battery_storage", r"bao quan|khong dung.{0,20}lau|luu tru|duoi 20"),
        ("charging_safety", r"sac qua dem|sac ngay|vua chay.{0,30}sac"),
        ("common_misconceptions", r"nghia la|unknown|thao duoc.{0,25}doi pin"),
        ("battery_safety", r"chong chay|chay no|an toan.{0,15}pin|pin.{0,15}(?:chay|no)"),
        ("warranty", r"bao hanh"),
        ("maintenance", r"bao duong"),
    )
    return next((topic for topic, pattern in rules if re.search(pattern, value)), None)


def search_policy_rag(query: str, vehicle_id: str | None = None, top_k: int = 3) -> dict[str, Any]:
    """Retrieve trusted Data v4 RAG document chunks for policy, safety, and operational questions."""
    chunks = _rag_chunks()
    caps = _capabilities()
    query_norm = _norm(query)
    query_terms = _terms(query)
    preferred_topic = _routed_topic(query)
    scored = []
    for chunk in chunks:
        if not _allowed(chunk, vehicle_id, caps):
            continue
        haystack = f"{chunk.get('topic', '')} {chunk.get('text', '')}"
        overlap = len(query_terms & _terms(haystack))
        hint_bonus = sum(4 for hint in TOPIC_HINTS.get(chunk.get("topic"), ()) if hint in query_norm)
        vehicle_bonus = 3 if vehicle_id and chunk.get("vehicle_id") == vehicle_id else 0
        route_bonus = 20 if preferred_topic == chunk.get("topic") else 0
        score = overlap + hint_bonus + vehicle_bonus + route_bonus
        if score:
            scored.append((score, chunk))
    scored.sort(key=lambda item: (-item[0], item[1]["chunk_id"]))
    selected = [c for _, c in scored[:top_k]]

    top_chunk = selected[0] if selected else None
    return {
        "status": "success" if selected else "not_found",
        "query": query,
        "vehicle_id": vehicle_id,
        "topic": top_chunk.get("topic") if top_chunk else preferred_topic,
        "chunks": [
            {
                "chunk_id": c["chunk_id"],
                "topic": c.get("topic"),
                "text": c.get("text"),
                "path": c.get("path"),
            }
            for c in selected
        ],
        "source": {
            "file": "data_v4/rag/processed/rag_chunks.jsonl",
            "id": top_chunk["chunk_id"] if top_chunk else "rag_corpus",
        },
        "sources": [
            {"file": "data_v4/rag/processed/rag_chunks.jsonl", "id": c["chunk_id"]}
            for c in selected
        ],
    }
