"""AI selects evidence relevance; code owns text, sources, scope and rendering."""
from copy import deepcopy


def review_request(question, context, frame, bundles, candidates):
    return {'question': question, 'previous_turn': context.get('last_outcome'),
            'confirmed_profile': context.get('profile', {}), 'query_frame': deepcopy(frame),
            'evidence_bundles': deepcopy(bundles),
            'related_candidates': [{'id': r['id'], 'text': r['text'],
                                    'source_ids': [s['source_id'] for s in r['sources']]}
                                   for r in candidates]}


def validate_review(proposal, bundles, candidates):
    if not isinstance(proposal, dict) or set(proposal) != {'units'}:
        raise ValueError('invalid evidence review shape')
    units = proposal['units']
    if not isinstance(units, list) or len(units) != len(bundles):
        raise ValueError('evidence review unit count')
    supplied = {r['id'] for r in candidates}
    for unit, bundle in zip(units, bundles):
        if not isinstance(unit, dict) or set(unit) != {'status', 'related_ids'}:
            raise ValueError('invalid evidence review unit')
        status, ids = unit['status'], unit['related_ids']
        if status not in {'direct', 'related_only', 'none', 'needs_info'}:
            raise ValueError('invalid evidence review status')
        if (not isinstance(ids, list) or len(ids) > 3 or
                any(not isinstance(i, str) or i not in supplied for i in ids) or len(set(ids)) != len(ids)):
            raise ValueError('unknown/duplicate related evidence ID')
        if (status == 'related_only') != bool(ids):
            raise ValueError('related evidence/status mismatch')
        if status == 'direct' and (bundle['status'] != 'grounded' or not bundle['facts']):
            raise ValueError('cannot promote missing/partial evidence to direct')
        if status == 'needs_info' and bundle['status'] != 'needs_info':
            raise ValueError('cannot invent a missing user condition')
    return deepcopy(proposal)


def related_items(review, bundles, candidates, data, frame=None):
    by_id = {r['id']: r for r in candidates}
    items = []
    for index, (assessment, bundle) in enumerate(zip(review['units'], bundles)):
        status = assessment['status']
        if status == 'direct':
            items.extend({'text': f['text'], 'sources': [data.cite(f['source_id'])]}
                         for f in bundle['facts'])
        elif status == 'needs_info':
            items.extend({'text': m, 'sources': []} for m in bundle['missing'])
        else:
            items.append({'text': 'Chưa có chứng cứ trực tiếp đủ để trả lời câu hỏi này.', 'sources': []})
            planned = (frame or {}).get('question_units', [])
            if index < len(planned) and planned[index].get('canonical_question'):
                items.append({'text': 'Yêu cầu chưa được trả lời trực tiếp: ' +
                              planned[index]['canonical_question'], 'sources': []})
            for missing in bundle['missing']:
                text = missing
                for name, label in {'price_vnd': 'giá', 'range_km': 'quãng đường',
                                    'charging_hours': 'thời gian sạc'}.items():
                    text = text.replace(name, label)
                for identity, vehicle in data.by_id.items():
                    text = text.replace(identity, vehicle['name'])
                items.append({'text': text, 'sources': []})
            if status == 'related_only':
                items.append({'text': 'Dưới đây chỉ là thông tin liên quan, không phải kết luận cho yêu cầu bạn hỏi.',
                              'sources': []})
                for identity in assessment['related_ids']:
                    row = by_id[identity]
                    # The AI chooses IDs, never authors quotations or citations.
                    items.append({'text': 'Trích dữ liệu liên quan: ' + row['text'],
                                  'sources': row['sources']})
            else:
                items.append({'text': 'Chưa xác định được phần dữ liệu liên quan phù hợp để đưa ra.',
                              'sources': []})
    return items
