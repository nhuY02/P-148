"""Bounded source-plan repair. Never guess an evidence identity or fact."""
from copy import deepcopy
from providers import ProviderError
from source_answers import select


def diagnosis(plan, rows, exc):
    ids = plan.get('selected_ids') if isinstance(plan, dict) else None
    known = {r['id'] for r in rows}
    strings = [i for i in ids if isinstance(i, str)] if isinstance(ids, list) else []
    return {'type': type(exc).__name__, 'reason': str(exc),
            'selected_ids': deepcopy(ids[:40]) if isinstance(ids, list) else ids,
            'unknown_ids': [i for i in strings if i not in known][:40],
            'duplicate_ids': list(dict.fromkeys(i for i in strings if strings.count(i) > 1))[:40],
            'id_count': len(ids) if isinstance(ids, list) else None,
            'invalid_id_type': not isinstance(ids, list) or any(not isinstance(i, str) for i in ids)}


def recover(plan, rows, question, writer, request):
    original = deepcopy(plan)
    known = {r['id'] for r in rows}
    trace = {'applied': False, 'retried': False, 'attempts': [], 'usage': []}

    def checked(candidate):
        candidate = deepcopy(candidate)
        ids = candidate.get('selected_ids') if isinstance(candidate, dict) else None
        # Dedup only an entirely known, within-limit shortlist. No partial salvage.
        if (isinstance(ids, list) and len(ids) <= 20 and
                all(isinstance(i, str) and i in known for i in ids)):
            unique = list(dict.fromkeys(ids))
            if unique != ids:
                trace['deduplicated_ids'] = deepcopy(ids)
                candidate['selected_ids'] = unique
        return candidate, select(candidate, rows, question)

    try:
        candidate, selected = checked(plan)
        trace['applied'] = candidate != original
        return candidate, selected, trace, None
    except (ValueError, KeyError, TypeError) as exc:
        trace['attempts'].append(diagnosis(original, rows, exc))
    trace['retried'] = True
    try:
        repair_request = deepcopy(request)
        repair_request['source_repair'] = {**trace['attempts'][0],
            'rejected_selection': original, 'instruction':
            'Sửa kế hoạch chứng cứ bằng ID chính xác trong evidence; không tự đoán ID. '
            'Không đủ chứng cứ thì none, hoặc related_only với phần có nguồn. '
            'Đây chỉ là sửa chứng cứ: không đọc lại feedback hoặc thay tool_requests.'}
        response = writer.plan_sources(repair_request)
        trace['usage'].append(response.get('usage') or {})
        proposed = response['selection']
        # Repair cannot change the already assessed feedback or tool plan.
        if isinstance(proposed, dict) and isinstance(original, dict) and 'tool_requests' in original:
            proposed = {**proposed, 'tool_requests': deepcopy(original['tool_requests'])}
        candidate, selected = checked(proposed)
        trace['applied'] = True
        return candidate, selected, trace, None
    except (ProviderError, ValueError, KeyError, TypeError, TimeoutError) as exc:
        trace['attempts'].append(diagnosis(locals().get('proposed'), rows, exc))
        # An otherwise well-formed empty answer plan cannot support a claim.
        # Abstain after the single repair attempt; do not choose substitute facts.
        if (isinstance(exc, ValueError) and str(exc) == 'answer without evidence' and
                isinstance(locals().get('proposed'), dict) and
                set(proposed) == {'status', 'selected_ids', 'price_query', 'tool_requests'} and
                proposed['selected_ids'] == [] and proposed['price_query'] is None and
                proposed['tool_requests'] == []):
            abstained = {**proposed, 'status': 'none'}
            selected = select(abstained, rows, question)
            trace.update(applied=True, outcome='abstained_no_evidence')
            return abstained, selected, trace, None
        return original, [], trace, {'type': type(exc).__name__, 'reason': str(exc)}
