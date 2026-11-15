"""Compact display over verified catalog facts; never a retrieval or fact filter."""
import re
from copy import deepcopy
from data_source import fold


def wants_full_catalog(message):
    text = fold(message)
    # A negative request to enumerate must not trigger a full response.
    text = re.sub(r'\b(?:khong|ko|chua)\s+(?:can\s+)?'
                  r'(?:(?:liet ke|xem|hien thi|cho xem)\s+)?'
                  r'(?:tat ca|het|toan bo|day du)\b', '', text)
    return bool(re.search(r'\b(?:tat ca|toan bo|day du|liet ke het|xem het)\b', text))


def present_catalog(frame, bundles, items, message, render, limit=5):
    if len(frame['question_units']) != 1 or len(bundles) != 1:
        return None
    unit, bundle = frame['question_units'][0], bundles[0]
    if (unit['operation'] != 'list' or unit['field'] is not None or unit['conditions']
            or unit['negated'] or bundle['status'] != 'grounded'):
        return None
    facts = bundle['facts']
    if len(items) != len(facts) or not facts or any(not any(c['field'] == 'field' and c['value'] == 'catalog'
                               for c in f['conditions']) for f in facts):
        return None
    models = {}
    for fact in facts:
        models.setdefault(fact['entity_id'], fact)
    if len(models) <= limit:
        return None
    full_answer, full_citations = render(items)
    meta = {'mode': 'catalog_full', 'total_models': len(models),
            'shown_entity_ids': list(models), 'full_answer': full_answer,
            'full_citations': deepcopy(full_citations)}
    if wants_full_catalog(message):
        return full_answer, full_citations, meta
    # Spread examples across name prefixes, without asserting a product taxonomy,
    # price ranking or suitability. Every displayed name remains an actual fact.
    selected, prefixes = [], set()
    for identity, fact in models.items():
        prefix = fold(fact['text']).split()[0]
        if prefix not in prefixes:
            selected.append(identity)
            prefixes.add(prefix)
        if len(selected) == limit:
            break
    for identity in models:
        if len(selected) == limit:
            break
        if identity not in selected:
            selected.append(identity)
    examples, citations = render([item for fact, item in zip(facts, items)
                                 if fact['entity_id'] in selected])
    answer = (f'Danh mục hiện có {len(models)} mẫu xe. Dưới đây là bản xem nhanh với '
              f'{len(selected)} mẫu, chưa phải toàn bộ danh sách:\n' + examples +
              '\nBạn muốn tìm hiểu mẫu nào hoặc xem danh sách đầy đủ?')
    meta.update(mode='catalog_preview', shown_entity_ids=selected)
    return answer, citations, meta
