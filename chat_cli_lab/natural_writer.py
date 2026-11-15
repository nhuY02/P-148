"""Natural wording with code checks and a separate semantic review."""
from copy import deepcopy
from collections import Counter
import hashlib
import json
import re
from datetime import date
from composition import _numbers
from data_source import fold
from parse import has_private_data
from grounded_writer import parse_proposal

def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True).encode()).hexdigest()

def units(text):
    q = re.sub(r'\b(?:vnd|dong)\b', 'vnd', fold(text))
    return Counter(re.findall(r'\d+(?:[.,]\d+)*\s*(km/h|km|kwh|wh|kw|w|gio|phut|vnd|pin|kg|cm|mm|v|a|ah|mah|%)(?!\w)', q))

def fact_numbers(text):
    # A policy identifier is metadata, not another effective date in the prose.
    text = re.sub(r'\b[a-z]+(?:_[a-z]+)+_\d{4}_\d{2}_\d{2}\b', '', text)
    return _numbers(text)


def negative_numbers(text):
    # A date hyphen or a dash in a numeric range is not a unary minus.
    return Counter(next(iter(_numbers(number))) for number in re.findall(
        r'(?<!\w)[-−–]\s*(\d+(?:[.,]\d+)*)', text))

def dates(text):
    text = re.sub(r'\b[a-z]+(?:_[a-z]+)+_\d{4}_\d{2}_\d{2}\b', '', text)
    result = Counter()
    for year, month, day in re.findall(r'\b(\d{4})-(\d{1,2})-(\d{1,2})\b', text):
        result.update([date(int(year),int(month),int(day)).isoformat()])
    for day, month, year in re.findall(r'\b(\d{1,2})[/-](\d{1,2})[/-](\d{4})\b', text):
        result.update([date(int(year),int(month),int(day)).isoformat()])
    for day, month, year in re.findall(r'\b(\d{1,2})\s*thang\s*(\d{1,2})\s*nam\s*(\d{4})\b', fold(text)):
        result.update([date(int(year),int(month),int(day)).isoformat()])
    return result

def quantities(text):
    q = re.sub(r'\b(?:vnd|dong)\b', 'vnd', fold(text))
    result = Counter()
    for value, unit in re.findall(r'(\d+(?:[.,]\d+)*)\s*(km/h|km|kwh|wh|kw|w|gio|phut|vnd|pin|kg|cm|mm|v|a|ah|mah|%)(?!\w)', q):
        result.update([(next(iter(_numbers(value))), unit)])
    return result

def allowances(original, records):
    numbers, allowed_units, allowed_quantities = Counter(), Counter(), Counter()
    for record in records:
        if record.get('text') != original['text'] or record.get('sources') != original['sources']:
            continue
        for condition in record.get('conditions', []):
            if type(condition.get('value')) in (int, float):
                numbers.update(_numbers(str(condition['value'])))
                if condition.get('unit') not in (None, 'count'):
                    allowed_units.update(units(str(condition['value']) + ' ' + condition['unit']))
                    allowed_quantities.update(quantities(str(condition['value']) + ' ' + condition['unit']))
                elif condition.get('field') == 'battery_count':
                    allowed_units.update(units(str(condition['value']) + ' pin'))
                    allowed_quantities.update(quantities(str(condition['value']) + ' pin'))
    return numbers, allowed_units, allowed_quantities

def local_check(proposal, base, data, context_vehicles=(), records=(), *,
                concise=False, question=''):
    proposal = parse_proposal(proposal)
    if len(proposal['answer_parts']) != len(base):
        raise ValueError('rewrite part coverage changed')
    items = []
    for i, (part, original) in enumerate(zip(proposal['answer_parts'], base)):
        text = part['text'].strip()
        if part['id'] != f'item-{i}' or has_private_data(text):
            raise ValueError('rewrite id/privacy mismatch')
        allowed_numbers, allowed_units, allowed_quantities = allowances(original, records)
        before_numbers, after_numbers = fact_numbers(original['text']), fact_numbers(text)
        question_numbers = fact_numbers(question)
        question_units = units(question)
        question_quantities = quantities(question)
        if (not concise and before_numbers-after_numbers) or (
                (after_numbers-before_numbers)-allowed_numbers)-question_numbers:
            raise ValueError('rewrite changed number')
        if ((not concise and negative_numbers(original['text']) != negative_numbers(text)) or
                (concise and negative_numbers(text)-negative_numbers(original['text']))):
            raise ValueError('rewrite changed numeric sign')
        if ((not concise and dates(text) != dates(original['text'])) or
                (concise and dates(text)-dates(original['text']))):
            raise ValueError('rewrite changed effective date')
        before_units, after_units = units(original['text']), units(text)
        if (not concise and before_units-after_units) or (
                (after_units-before_units)-allowed_units)-question_units:
            raise ValueError('rewrite changed unit')
        before_quantities, after_quantities = quantities(original['text']), quantities(text)
        if (not concise and before_quantities-after_quantities) or (
                (after_quantities-before_quantities)-allowed_quantities)-question_quantities:
            raise ValueError('rewrite changed value/unit relation')
        before, after = set(data.vehicles_in(original['text'])), set(data.vehicles_in(text))
        if ((not concise and before and after != before) or
                (before and not after.issubset(before)) or
                (not before and not after.issubset(set(context_vehicles)))):
            raise ValueError('rewrite changed vehicle')
        if re.search(r'https?://|\[\d+\]', text):
            raise ValueError('writer must not create citations')
        items.append({'text': text, 'sources': deepcopy(original['sources'])})
    canonical = proposal['canonical_question']
    if canonical is not None and has_private_data(canonical):
        raise ValueError('private canonical question')
    return items

def validate_review(value, ids, has_canonical):
    if not isinstance(value, dict) or set(value) != {'canonical_equivalent', 'parts'}:
        raise ValueError('invalid rewrite review')
    if type(value['canonical_equivalent']) is not bool or not isinstance(value['parts'], list):
        raise ValueError('invalid rewrite review types')
    if len(value['parts']) != len(ids):
        raise ValueError('missing rewrite review parts')
    for item, expected in zip(value['parts'], ids):
        if (not isinstance(item, dict) or set(item) != {'id', 'entailed', 'complete'}
                or item['id'] != expected or type(item['entailed']) is not bool
                or type(item['complete']) is not bool):
            raise ValueError('invalid rewrite part review')
        if not item['entailed'] or not item['complete']:
            raise ValueError('rewrite unsupported or omitted qualification')
    if has_canonical and not value['canonical_equivalent']:
        raise ValueError('canonical question changed meaning')
    return value

def apply(writer, response, request, base, data):
    proposal = parse_proposal(response['proposal'])
    context_vehicles = data.vehicles_in(request['question'])
    concise = request.get('concise') is True
    items = local_check(proposal, base, data, context_vehicles,
                        request.get('selected_evidence', []), concise=concise,
                        question=request['question'])
    canonical = proposal['canonical_question']
    if not request.get('canonical_allowed', False) and canonical is not None:
        raise ValueError('canonical not public or answer incomplete')
    if canonical is not None:
        from verified_cache import public_request
        from parse import parse_message
        if not public_request(canonical, parse_message(canonical, data)):
            raise ValueError('canonical contains a private profile')
    expected = [{'id': f'item-{i}', 'text': p['text']} for i, p in enumerate(base)]
    unchanged = proposal['answer_parts'] == expected and canonical == request.get('canonical_reference')
    if unchanged:
        return items, {'applied': True, 'acceptance': 'validated', 'canonical_question': canonical,
            'usage': response.get('usage', {}), 'verification': {'called': False, 'reason': 'literal_evidence'}}
    if canonical is not None and (_numbers(canonical) != _numbers(request['question'])
            or set(data.vehicles_in(canonical)) != set(context_vehicles)):
        raise ValueError('canonical changed vehicle or numeric scope')
    reviewed = writer.verify_rewrite({'question': request['question'], 'canonical_question': canonical,
        'original_parts': expected, 'proposed_parts': proposal['answer_parts'],
        'selected_evidence': request.get('selected_evidence', []),
        'tool_results': request.get('tool_results', []), 'answer_status': request.get('answer_status'),
        'concise': concise})
    verdict = validate_review(reviewed['assessment'], [p['id'] for p in expected], canonical is not None)
    proof = {'version': 1, 'evidence_hash': digest(base), 'rewritten_hash': digest(items),
        'canonical_question': canonical, 'context_vehicles': context_vehicles,
        'approved': True, 'canonical_equivalent': verdict['canonical_equivalent'],
        'concise': concise}
    return items, {'applied': True, 'acceptance': 'validated', 'canonical_question': canonical,
        'usage': response.get('usage', {}), 'rewrite_proof': proof,
        'verification': {'called': True, 'applied': True, 'assessment': verdict, 'usage': reviewed.get('usage', {})}}

def check_saved(items, base, proof, canonical, data, question, records=()):
    if (not isinstance(proof, dict) or proof.get('version') != 1 or proof.get('approved') is not True
            or proof.get('evidence_hash') != digest(base) or proof.get('rewritten_hash') != digest(items)
            or proof.get('canonical_question') != canonical
            or proof.get('context_vehicles') != data.vehicles_in(question)
            or canonical is not None and proof.get('canonical_equivalent') is not True):
        raise ValueError('rewrite proof mismatch')
    proposed = {'canonical_question': canonical,
        'answer_parts': [{'id': f'item-{i}', 'text': p['text']} for i, p in enumerate(items)]}
    if local_check(proposed, base, data, proof['context_vehicles'], records,
                   concise=proof.get('concise') is True, question=question) != items:
        raise ValueError('rewrite sources changed')
