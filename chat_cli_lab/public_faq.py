"""Version 2 public FAQ admission and evidence revalidation."""
import hashlib
import json
from copy import deepcopy
from executor import EvidenceExecutor
from composition import validate_grounded
from parse import has_private_data

SLOTS = ("vehicles", "price_type", "price_context", "location", "battery_count",
         "charge_type", "charge_method", "feature", "attribute", "policy_topic",
         "negated_feature", "quoted_amount_vnd", "ask_battery_inclusion")
PRIVATE = ("budget_vnd", "monthly_income_vnd", "down_payment_vnd",
           "monthly_payment_limit_vnd", "daily_km", "age_years", "term_months")


def reusable(slots, message):
    return not (has_private_data(message) or any(slots.get(k) is not None for k in PRIVATE)
                or any(slots.get(k) for k in ("student", "university_student", "delivery_rider",
                                             "planner_private", "signed_amount_ambiguous"))
                or slots.get("price_context") == "installment")


def signature(slots):
    return {k: slots.get(k) for k in SLOTS}


def public_key(frame, bundles, items, fingerprint):
    payload = {"schema": 2, "frame": frame, "bundles": bundles,
               "answer_parts": items, "fingerprint": fingerprint}
    return hashlib.sha256(json.dumps(payload, sort_keys=True, ensure_ascii=False,
                                    separators=(",", ":")).encode()).hexdigest()


def save_public(store, data, frame, bundles, items, writer, slots, message,
                intent, conditions, pending=False, commit_reason=None, replaces_key=None,
                source_records=None):
    if pending or not reusable(slots, message):
        return {"saved": False, "reason": "session_or_pending"}
    if source_records is not None:
        from source_answers import evidence_pool
        if (len(source_records) != 1 or source_records[0]['field'] == 'document' or
                not writer.get('applied') or not writer.get('canonical_question') or
                conditions is None or conditions['numeric']):
            return {'saved': False, 'reason': 'not_verified_reusable_lookup'}
        record = source_records[0]
        expected = EvidenceExecutor(data)._lookup(data.by_id[record['entity_id']], record['field'], [], slots)
        if (record['entity_id'] not in slots.get('vehicles', []) or not expected or
                expected[0]['text'] != record['text'] or expected[1] != record['conditions']):
            return {'saved': False, 'reason': 'source_condition_mismatch'}
        fresh = {r['id']: r for r in evidence_pool(data)}
        if any(fresh.get(r['id']) != r for r in source_records):
            return {'saved': False, 'reason': 'source_changed'}
        original = [{'text': r['text'], 'sources': r['sources']} for r in source_records]
        if items != original:
            return {'saved': False, 'reason': 'source_answer_changed'}
        key = public_key({'source_records': source_records}, [], items, data.fingerprint)
        if commit_reason not in {'explicit_accept', 'topic_change', 'session_close'}:
            return {'saved': False, 'reason': 'awaiting_feedback', 'key': key}
        metadata = {**conditions, 'schema_version': 2, 'source_records': deepcopy(source_records),
                    'slot_signature': signature(slots),
                    'feedback_policy': {'event': commit_reason, 'user_confirmed': commit_reason == 'explicit_accept'}}
        store.save(key, writer['canonical_question'], intent, json.dumps(items, ensure_ascii=False),
                   'grounded', [s for i in items for s in i['sources']], data.fingerprint,
                   validation=metadata, replaces_key=replaces_key)
        return {'saved': True, 'reason': 'verified_public', 'schema': 2, 'key': key}
    if (not writer.get("applied") or writer.get("acceptance") != "validated" or
            not writer.get("canonical_question") or len(bundles) != 1 or
            bundles[0]["status"] != "grounded" or len(frame["question_units"]) != 1 or
            frame["question_units"][0]["operation"] != "lookup" or
            frame["question_units"][0]["conditions"] or conditions is None or
            conditions["numeric"] or not items or any(not i["sources"] for i in items)):
        return {"saved": False, "reason": "not_verified_reusable_lookup"}
    clean = deepcopy(frame)
    clean["question_units"][0]["canonical_question"] = None
    if EvidenceExecutor(data).execute(clean, message, slots) != bundles:
        return {"saved": False, "reason": "evidence_changed_before_save"}
    original = [{"text": f["text"], "sources": [data.cite(f["source_id"])]}
                for b in bundles for f in b["facts"]]
    if len(items) != len(original) or any(i["sources"] != o["sources"] for i, o in zip(items, original)):
        return {"saved": False, "reason": "save_source_mismatch"}
    try:
        validate_grounded({"canonical_question": writer["canonical_question"],
                           "answer_parts": [{"id": f"item-{i}", "text": item["text"]}
                                            for i, item in enumerate(items)]},
                          clean, bundles, original, data, message)
    except (ValueError, KeyError, TypeError):
        return {"saved": False, "reason": "save_revalidation_failed"}
    key = public_key(clean, bundles, items, data.fingerprint)
    if commit_reason not in {'explicit_accept', 'topic_change', 'session_close'}:
        return {"saved": False, "reason": "awaiting_feedback", "key": key}
    metadata = {**conditions, "schema_version": 2, "query_frame": clean,
                "bundles": bundles, "slot_signature": signature(slots),
                "feedback_policy": {"event": commit_reason,
                                    "user_confirmed": commit_reason == 'explicit_accept'}}
    store.save(key, writer["canonical_question"], intent, json.dumps(items, ensure_ascii=False),
               "grounded", [s for i in items for s in i["sources"]], data.fingerprint,
               validation=metadata, replaces_key=replaces_key)
    return {"saved": True, "reason": "verified_public", "schema": 2, "key": key}


def check_public(row, metadata, items, slots, message, data):
    if metadata.get("schema_version") != 2 or not reusable(slots, message):
        raise ValueError("public_schema_or_private")
    if metadata.get("slot_signature") != signature(slots):
        raise ValueError("public_condition_changed")
    if any(source != data.cite(source["source_id"]) for item in items for source in item["sources"]):
        raise ValueError("public_source_metadata_changed")
    if 'source_records' in metadata:
        from source_answers import evidence_pool
        records = metadata['source_records']
        fresh = {r['id']: r for r in evidence_pool(data)}
        if (any(fresh.get(r['id']) != r for r in records) or
                items != [{'text': r['text'], 'sources': r['sources']} for r in records] or
                row['canonical_key'] != public_key({'source_records': records}, [], items, data.fingerprint)):
            raise ValueError('public_source_answer_changed')
        return
    frame = metadata["query_frame"]
    current = EvidenceExecutor(data).execute(frame, message, slots)
    if current != metadata["bundles"] or any(b["status"] != "grounded" for b in current):
        raise ValueError("public_evidence_changed")
    if row["canonical_key"] != public_key(frame, current, items, data.fingerprint):
        raise ValueError("public_key_changed")
    original = [{"text": f["text"], "sources": [data.cite(f["source_id"])]}
                for b in current for f in b["facts"]]
    proposal = {"canonical_question": row["canonical_question"],
                "answer_parts": [{"id": f"item-{i}", "text": item["text"]}
                                 for i, item in enumerate(items)]}
    validate_grounded(proposal, frame, current, original, data, message)
