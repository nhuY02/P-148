"""Reusable sourced answers: immediate admission, exact request scope, replay checks."""
import hashlib
import json
import re
from copy import deepcopy
from data_source import fold
from parse import has_private_data
from source_answers import evidence_pool, curated_evidence_pool, select, answer_items, validate_scope
from storage import cache_payload_hash


def equivalent_saved_key(store, data, key, stored_question, slots, selection, records, proof):
    """Reuse a certified canonical only when its entire source plan still agrees."""
    if not proof or proof.get('canonical_question') is None or selection['status'] != 'direct':
        return None
    from datetime import datetime
    from storage import now_utc
    at = now_utc()
    rows = store.db.execute("SELECT * FROM faq WHERE status='grounded' AND validation_version=3 "
                            "AND data_fingerprint=? AND expires_at>? ORDER BY canonical_key",
                            (data.fingerprint,at.isoformat())).fetchall()
    for raw in rows:
        row = dict(raw)
        if row['canonical_key'] == key or request_text(row['canonical_question']) != request_text(stored_question):
            continue
        try:
            old = json.loads(row['conditions_json'])
            if not isinstance(old, dict):
                continue
            if (datetime.fromisoformat(row['expires_at']) <= at or
                    old.get('tool_snapshot') or old['selection'] != selection or
                    old['source_records'] != records or not alias_scope_matches(old,slots,data)):
                continue
            check_answer(row,old,old['original_question'],{**slots,**old['scope']},data)
            return row['canonical_key']
        except (ValueError,KeyError,TypeError):
            continue
    return None


def request_text(question):
    return re.sub(r'\s+', ' ', fold(question)).strip(' ?.!,')


def scope(slots):
    return {k: slots.get(k) for k in ('explicit_vehicles', 'price_type', 'price_context',
        'location', 'battery_count', 'charge_type', 'charge_method', 'feature', 'attribute',
        'policy_topic', 'negated_feature', 'quoted_amount_vnd', 'ask_battery_inclusion',
        'budget_vnd', 'duration_limit_hours')}


def public_request(question, slots):
    if has_private_data(question) or any(slots.get(k) is not None for k in (
            'monthly_income_vnd', 'down_payment_vnd', 'monthly_payment_limit_vnd',
            'daily_km', 'age_years', 'term_months')) or any(slots.get(k) for k in (
            'student', 'university_student', 'delivery_rider', 'signed_amount_ambiguous')):
        return False
    q = request_text(question)
    if slots.get('budget_vnd') is not None and re.search(r'\b(?:toi(?!\s+(?:da|thieu)\b)|minh|em)\b', q):
        return False
    # These answers depend on a previous turn, not just the public question.
    return not re.search(r'\b(xe nay|mau nay|no|nhu tren|vua roi|thi sao|the con|toi da)$|\bxe nay\b|\bmau nay\b', q)

def alias_scope_matches(metadata, slots, data):
    target, actual = metadata['scope'], scope(slots)
    if target == actual:
        return True
    # The writer may spell out the default included-battery price in its canonical.
    differences = {k for k in target if target[k] != actual[k]}
    if (differences != {'price_type'} or
            {target['price_type'], actual['price_type']} != {'unspecified','purchase_with_battery'}):
        return False
    records = metadata['source_records']
    if not any(r['field']=='price_vnd' for r in records) or metadata.get('tool_snapshot'):
        return False
    from executor import EvidenceExecutor
    executor = EvidenceExecutor(data)
    for record in records:
        if record['field'] == 'price_vnd':
            expected = executor._lookup(data.by_id[record['entity_id']], 'price_vnd', [], slots)
            if not expected or expected[0]['text'] != record['text'] or expected[1] != record['conditions']:
                return False
    return True


def replay(data, question, selection, records, tool_snapshot=None):
    pool = evidence_pool(data)
    if any(record_id.startswith('curated:') for record_id in selection['selected_ids']):
        pool.extend(curated_evidence_pool(data))
    fresh = select(selection, pool, question)
    if fresh != records:
        raise ValueError('cached evidence changed')
    if tool_snapshot:
        from tool_answers import execute, answer_parts
        requests, refs = tool_snapshot['requests'], tool_snapshot['refs']
        actual = [execute(data, req, refs) for req in requests]
        if actual != tool_snapshot['results'] or any(r['status'] not in {'ok', 'partial'} for r in actual):
            raise ValueError('cached tool result changed or incomplete')
        items = answer_parts(actual)
        if records:
            items.extend(answer_items(selection, records))
        return items
    return answer_items(selection, fresh)


def save_answer(store, data, question, slots, selection, records, items, writer,
                replaces_key=None, tool_snapshot=None):
    if not public_request(question, slots):
        return {'saved': False, 'reason': 'session_specific'}
    if validate_scope(selection, records, data, slots)[1]['mismatches']:
        return {'saved': False, 'reason': 'source_condition_mismatch'}
    if tool_snapshot and (any(r.get('origin') == 'session' for r in tool_snapshot['refs'].values()) or
                         any(r.get('field') in {'vehicle_id', 'vehicle_ids'} for r in tool_snapshot['refs'].values())
                         and not slots.get('explicit_vehicles')):
        return {'saved': False, 'reason': 'context_dependent_tool'}
    if (selection['status'] != 'direct' or
            not writer.get('applied') or writer.get('acceptance') != 'validated' or
            (not records and not tool_snapshot)):
        return {'saved': False, 'reason': 'not_verified_answer'}
    if slots.get('budget_vnd') is not None and not selection['price_query'] and not tool_snapshot:
        return {'saved': False, 'reason': 'numeric_scope_not_replayed'}
    try:
        base = replay(data, question, selection, records, tool_snapshot)
        proof = writer.get('rewrite_proof')
        if proof:
            from natural_writer import check_saved
            check_saved(items, base, proof, writer.get('canonical_question'), data, question, records)
        elif base != items:
            raise ValueError('answer differs from replay')
        if any(has_private_data(i['text']) for i in items):
            raise ValueError('private answer')
    except (ValueError, KeyError, TypeError):
        return {'saved': False, 'reason': 'source_revalidation_failed'}
    identity = {'question': request_text(question), 'scope': scope(slots), 'fingerprint': data.fingerprint}
    key = hashlib.sha256(json.dumps(identity, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    metadata = {'schema_version': 3, 'request_text': identity['question'], 'scope': identity['scope'],
                'original_question': question, 'selection': deepcopy(selection),
                'source_records': deepcopy(records), 'tool_snapshot': deepcopy(tool_snapshot),
                'feedback_policy': {'event': 'verified_without_feedback', 'user_confirmed': False}}
    stored_question = writer.get('canonical_question') if proof else question
    stored_question = stored_question or question
    duplicate = (equivalent_saved_key(store,data,key,stored_question,slots,selection,records,proof)
                 if not replaces_key and not tool_snapshot else None)
    if duplicate:
        store.save_alias(duplicate,question,scope(slots))
        return {'saved':True,'reason':'verified_equivalent_existing','schema':3,'key':duplicate,
                'deduplicated':True}
    if proof:
        metadata['rewrite_proof'] = deepcopy(proof)
        metadata['saved_question'] = stored_question
    preserve = False
    old = store.peek(key)
    if old:
        try:
            previous = json.loads(old['conditions_json'])
            check_answer(old, previous, previous['original_question'], slots, data)
            preserve = (previous['scope'] == metadata['scope'] and previous['selection'] == selection
                        and previous['source_records'] == records and previous.get('tool_snapshot') == tool_snapshot)
        except (ValueError, KeyError, TypeError):
            pass
    store.save(key, stored_question, 'source_answer', json.dumps(items, ensure_ascii=False), 'grounded',
               [s for i in items for s in i['sources']], data.fingerprint,
               validation=metadata, replaces_key=replaces_key, preserve_aliases=preserve)
    if request_text(stored_question) != request_text(question):
        store.save_alias(key, question, metadata['scope'])
        from parse import parse_message
        canonical_slots = parse_message(stored_question, data)
        if public_request(stored_question, canonical_slots) and alias_scope_matches(metadata, canonical_slots, data):
            store.save_alias(key, stored_question, scope(canonical_slots))
    return {'saved': True, 'reason': 'verified_without_feedback', 'schema': 3, 'key': key}


def check_answer(row, metadata, question, slots, data):
    if (not isinstance(metadata, dict) or not isinstance(metadata.get('scope'), dict)
            or not isinstance(metadata.get('selection'), dict)
            or not isinstance(metadata.get('source_records'), list)
            or not isinstance(metadata.get('original_question'), str)
            or metadata.get('rewrite_proof') is not None and not isinstance(metadata['rewrite_proof'], dict)):
        raise ValueError('invalid cached source metadata')
    if not public_request(question, slots):
        raise ValueError('session specific')
    if metadata.get('schema_version') != 3 or metadata.get('request_text') != request_text(question):
        raise ValueError('request wording/scope requires AI assessment')
    if metadata['selection'].get('status') != 'direct':
        raise ValueError('cached answer was not direct')
    if metadata.get('scope') != scope(slots):
        raise ValueError('answer conditions changed')
    identity = {'question': metadata['request_text'], 'scope': metadata['scope'], 'fingerprint': data.fingerprint}
    expected_key = hashlib.sha256(json.dumps(identity, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    if (expected_key != row['canonical_key'] or request_text(metadata['original_question']) != metadata['request_text']
            or row['canonical_question'] != metadata.get('saved_question', row['canonical_question'])
            or not metadata.get('rewrite_proof') and request_text(row['canonical_question']) != metadata['request_text']):
        raise ValueError('cache request metadata changed')
    if metadata.get('payload_hash') != cache_payload_hash(row['canonical_key'], row['canonical_question'],
            row['intent'], row['answer'], row['sources_json'], row['data_fingerprint']):
        raise ValueError('cache payload changed')
    items = json.loads(row['answer'])
    expected = replay(data, metadata['original_question'], metadata['selection'],
                      metadata['source_records'], metadata.get('tool_snapshot'))
    if validate_scope(metadata['selection'], metadata['source_records'], data, slots)[1]['mismatches']:
        raise ValueError('cached source conditions do not answer request')
    if metadata.get('rewrite_proof'):
        from natural_writer import check_saved
        canonical = row['canonical_question'] if metadata['rewrite_proof'].get('canonical_question') is not None else None
        check_saved(items, expected, metadata['rewrite_proof'], canonical, data,
                    metadata['original_question'], metadata['source_records'])
    elif expected != items:
        raise ValueError('cached answer changed')
    if json.loads(row['sources_json']) != [s for i in items for s in i['sources']]:
        raise ValueError('cached answer or sources changed')
    return items
