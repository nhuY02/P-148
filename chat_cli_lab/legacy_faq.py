"""Read-only FAQ inventory; never promote an old row by schema alone."""
import argparse
import hashlib
import json
from datetime import datetime
from pathlib import Path
import re
import sqlite3
from contextlib import closing

from data_source import DataSource, fold
from parse import has_private_data, parse_message
from storage import now_utc


def row_visibility(row):
    """Label disk rows without claiming current source/TTL verification."""
    if row.get('validation_version') == 3:
        return 'Schema 3 — chỉ được hit sau kiểm câu hỏi, điều kiện và replay chứng cứ/tool hiện tại'
    if row.get("validation_version", 0) != 2:
        return "Legacy chưa xác minh — không được FAQ hit; giữ để kiểm toán"
    return "Schema 2 — chỉ được hit sau kiểm TTL, điều kiện và chứng cứ hiện tại"


def audit_row(row, data, at=None):
    reasons = []
    question = row.get("canonical_question") or ""
    private = (has_private_data(question) or re.search(
        r"toi la|sinh vien|hoc sinh|luong|thu nhap|ngan sach|tra truoc|tra gop|moi ngay", fold(question)))
    if row.get('validation_version') == 3:
        from verified_cache import public_request
        private = not public_request(question, parse_message(question, data))
    if private or row.get("parameterized"):
        reasons.append("private_or_parameterized")
    if not question.strip():
        reasons.append("blank_question")
    if row.get("data_fingerprint") != data.fingerprint:
        reasons.append("fingerprint_changed")
    try:
        expiry = datetime.fromisoformat(row["expires_at"])
        if expiry.tzinfo is None or expiry <= (at or now_utc()):
            reasons.append("expired_or_naive_date")
    except (KeyError, TypeError, ValueError):
        reasons.append("invalid_expiry")
    try:
        sources = json.loads(row["sources_json"])
        items = json.loads(row["answer"])
        if not isinstance(sources, list) or not sources or any(
                not isinstance(s, dict) or s.get("source_id") not in data.sources for s in sources):
            reasons.append("missing_or_invalid_sources")
        if not isinstance(items, list) or not items or any(
                not isinstance(i, dict) or not isinstance(i.get("text"), str) or
                not i["text"].strip() or has_private_data(i["text"]) for i in items):
            reasons.append("invalid_or_private_answer")
    except (KeyError, TypeError, ValueError):
        reasons.append("invalid_json")
    version = row.get("validation_version", 0)
    if version not in {2, 3}:
        reasons.append("legacy_requires_frame_and_answer_reverification")
        if not row.get("conditions_json"):
            reasons.append("missing_conditions_metadata")
        classification = "blocked_legacy"
    else:
        from faq_hit import validate_hit
        from logic import key_for
        class Snapshot:
            def peek(self, key):
                return row if key == row.get("canonical_key") else None
            def alias_matches(self, *_):
                return False  # Inventory validates the original scope, not aliases.
        try:
            # Inventory checks the stored public scope. Canonical wording need
            # not reproduce parser flags of the original user phrasing.
            metadata = json.loads(row.get("conditions_json") or "{}")
            if not isinstance(metadata, dict):
                raise ValueError('invalid FAQ metadata')
            if version == 3:
                question = metadata['original_question']
            slots = parse_message(question, data)
            from public_faq import SLOTS
            stored_slots = (metadata.get('scope') if version == 3 else metadata.get("slot_signature")) or {}
            allowed = stored_slots if version == 3 else SLOTS
            slots.update({k: stored_slots[k] for k in allowed if k in stored_slots})
            checked = validate_hit({"selected_key": row["canonical_key"], "relevance": "related", "confidence": 1},
                                   [{"canonical_key": row["canonical_key"]}], question,
                                   slots, Snapshot(), data, key_for, at)
            if not checked.valid:
                reasons.append(checked.reason)
        except (KeyError, TypeError, ValueError):
            reasons.append(f"schema{version}_revalidation_error")
        classification = "eligible_after_runtime_gate" if not reasons else f"blocked_schema{version}"
    # Do not export questions, answers, PII, or a possibly raw legacy key.
    return {"row_ref": hashlib.sha256(str(row.get("canonical_key", "")).encode()).hexdigest()[:16],
            "version": version, "classification": classification, "reasons": sorted(set(reasons))}


def audit_database(path, data):
    path = Path(path).resolve()
    before = hashlib.sha256(path.read_bytes()).hexdigest()
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA query_only=ON")
        rows = [dict(r) for r in db.execute("SELECT * FROM faq ORDER BY canonical_key")]
    entries = [audit_row(row, data) for row in rows]
    after = hashlib.sha256(path.read_bytes()).hexdigest()
    if before != after:
        raise RuntimeError("Database changed during inventory; retry from a stable snapshot")
    return {"schema": 1, "mode": "read_only_no_migration", "rows": len(entries),
            "database_sha256": before, "unchanged": True, "entries": entries}


def main(argv=None):
    parser = argparse.ArgumentParser(description="Read-only inventory; never edits/migrates FAQ")
    parser.add_argument("--db", type=Path, default=Path(__file__).parent / "state/faq.sqlite3")
    parser.add_argument("--data-root", type=Path, default=Path(__file__).parent.parent / "data_v4")
    args = parser.parse_args(argv)
    print(json.dumps(audit_database(args.db, DataSource(args.data_root)), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
