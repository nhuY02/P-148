"""Compact semantic review backed by independent cache replay, never a source lookup."""
import json
import re
from verified_cache import scope, public_request, request_text, alias_scope_matches
from faq_hit import HitCheck, validate_hit


def describe(row):
    metadata = json.loads(row['conditions_json'])
    return {'key': row['canonical_key'], 'question': row['canonical_question'],
            'scope': metadata.get('scope'), 'status': metadata.get('selection', {}).get('status'),
            'evidence': [{'entity': r.get('entity_id'), 'field': r.get('field'),
                          'text': r.get('text', '')[:600], 'conditions': r.get('conditions')}
                         for r in metadata.get('source_records', [])[:20]],
            'has_tools': bool(metadata.get('tool_snapshot'))}


def eligibility_result(item, message, slots, store, data, key_for):
    row = store.peek(item['canonical_key'])
    if not row or row['validation_version'] != 3 or not public_request(message, slots):
        return None, 'missing_schema3_or_private_request'
    try:
        metadata = json.loads(row['conditions_json'])
        # Only direct source answers initially. Related/tool scopes need separate evaluation.
        if not alias_scope_matches(metadata, slots, data):
            return None, 'scope_mismatch'
        if metadata['selection']['status'] != 'direct' or metadata.get('tool_snapshot'):
            return None, 'not_direct_source_faq'
        original = metadata['original_question']
        if re.findall(r'\d+(?:[.,]\d+)*', request_text(original)) != re.findall(r'\d+(?:[.,]\d+)*', request_text(message)):
            return None, 'numeric_scope_mismatch'
        check = validate_hit({'selected_key': row['canonical_key'], 'relevance': 'related', 'confidence': 1},
                             [item], original, {**slots, **metadata['scope']}, store, data, key_for)
        return (describe(row), 'eligible') if check.valid else (None, check.reason)
    except (KeyError, ValueError, TypeError) as exc:
        return None, 'invalid_metadata:' + type(exc).__name__


def eligible(item, message, slots, store, data, key_for):
    return eligibility_result(item, message, slots, store, data, key_for)[0]


def replay_jev_selection(item, message, slots, store, data, key_for):
    """Use Jev's accepted FAQ choice for this turn when code proves exact scope/replay.

    This does not create an alias. It only permits a one-turn answer from a direct,
    public schema3 FAQ whose scope and numeric inputs match and whose saved evidence
    still replays against the current data fingerprint.
    """
    if not eligible(item, message, slots, store, data, key_for):
        return None
    row = store.peek(item['canonical_key'])
    if not row:
        return None
    try:
        metadata = json.loads(row['conditions_json'])
        original = metadata['original_question']
        replayed = validate_hit({'selected_key': row['canonical_key'],
                                 'relevance': 'related', 'confidence': 1.0},
                                [item], original, {**slots, **metadata['scope']}, store, data, key_for)
    except (KeyError, ValueError, TypeError):
        return None
    if not replayed.valid:
        return None
    return HitCheck(True, 'jev_selected_scope_replay', replayed.row, replayed.items)


def validate_assessment(value, keys):
    if (not isinstance(value, dict) or set(value) != {'selected_key', 'relation', 'confidence'}
            or value['relation'] not in {'equivalent', 'related', 'different', 'uncertain'}
            or type(value['confidence']) not in (int, float) or not 0 <= value['confidence'] <= 1
            or value['selected_key'] is not None and value['selected_key'] not in keys
            or value['relation'] == 'equivalent' and value['selected_key'] is None):
        raise ValueError('invalid FAQ equivalence assessment')
    return value


def contract_for(item, store, data, key_for):
    """Describe a valid original FAQ even when current query conditions differ."""
    from parse import parse_message
    row = store.peek(item['canonical_key'])
    if not row:
        return None
    try:
        metadata = json.loads(row['conditions_json'])
        if not isinstance(metadata, dict):
            return None
        question = metadata.get('original_question', row['canonical_question'])
        if not isinstance(question, str):
            return None
    except (ValueError, TypeError):
        return None
    return eligible(item, question, parse_message(question, data), store, data, key_for)
