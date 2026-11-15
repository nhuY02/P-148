"""Entity-scoped source context with targeted, bounded expansion."""
from copy import deepcopy
import json
import re

from parse import ATTRIBUTE_PATTERNS, FEATURE_PATTERNS, normalized


def public_rows(rows):
    return [{k:v for k,v in row.items() if k != 'sources'} |
            {'source_ids':[s['source_id'] for s in row['sources']]} for row in rows]


def pack_source_request(request):
    """Lossless tables remove repeated keys; texts and conditions stay intact."""
    packed = deepcopy(request)
    for key,columns in (
            ('evidence', ['id','text','entity_id','field','conditions','number','source_ids']),
            ('evidence_index', ['id','entity_id','field','preview','preview_only'])):
        if key in packed:
            packed[key] = {'columns':columns,
                           'rows':[[r.get(c) for c in columns] for r in packed[key]]}
    return packed


def initial_source_ids(request, catalog, docs, scoped, entities):
    """Open facts matching the question; leave every other ID in the index."""
    facets = request.get('query_facets') or {}
    q = normalized(request.get('question', ''))
    fields = set()
    if facets.get('attribute') in ATTRIBUTE_PATTERNS:
        fields.add(facets['attribute'])
    if facets.get('feature') in FEATURE_PATTERNS:
        fields.add('feature:' + facets['feature'])
    if facets.get('budget_vnd_present') or re.search(r'\bgia\b|bao nhieu tien|re nhat|dat nhat', q):
        fields.add('price_vnd')
    if re.search(r'tam hoat dong|quang duong|di duoc bao xa|moi lan sac', q):
        fields.add('range_km')
    if re.search(r'thoi gian sac|sac bao lau|sac nhanh', q):
        fields.add('charging_hours')
    if facets.get('intent') == 'recommend_vehicle':
        fields.update({'price_vnd', 'max_speed_kmh'})
    if re.search(r'thue pin|phi thue', q):
        fields.add('policy:rental')
    if re.search(r'\bhoc sinh\b|\bbang lai\b|giay phep lai xe', q):
        fields.add('license_requirement')
    if re.search(r'cho hang|giao hang|shipper|tai trong|cho duoc bao nhieu kg', q):
        fields.add('payload_kg')
    if re.search(r'\bcop\b|thung hang|giao do an', q):
        fields.add('storage_liters')
    opened = {r['id'] for r in catalog if (not scoped or r['entity_id'] in entities)
              and (r['field'] == 'catalog' or r['field'] in fields or
                   (scoped and not fields))}
    patterns = [pattern for pattern in (ATTRIBUTE_PATTERNS.get(facets.get('attribute')),
                                        FEATURE_PATTERNS.get(facets.get('feature'))) if pattern]
    if patterns:
        opened.update(r['id'] for r in docs
                      if (not scoped or r['entity_id'] in entities or r['entity_id'] is None)
                      and any(re.search(pattern, normalized(r['text'])) for pattern in patterns))
    return opened


def plan_with_context(writer, request, rows, tools_enabled=True):
    full = public_rows(rows)
    by_id = {r['id']:r for r in full}
    catalog = [r for r in full if r['field'] != 'document']
    docs = [r for r in full if r['field'] == 'document']
    trace = {'total_records':len(full), 'catalog_records':len(catalog),
             'document_records':len(docs), 'stages':[],
             'full_characters':len(json.dumps({**request,'evidence':full},ensure_ascii=False)),
             'tools_enabled':bool(tools_enabled), 'suppressed_tool_requests':0}
    scope = request.get('context',{}).get('turn_context') or {}
    entities = set(scope.get('vehicle_ids',[]))
    known_entities = entities.issubset({r['entity_id'] for r in catalog})
    scoped = bool(entities) and known_entities and scope.get('origin') in {'explicit', 'session'}
    broad_intent = (request.get('query_facets') or {}).get('intent') in {
        'compare_vehicles', 'recommend_vehicle'}
    recommend = (request.get('query_facets') or {}).get('intent') == 'recommend_vehicle'
    if recommend:
        facets = request.get('query_facets') or {}
        recommendation_fields = {'catalog', 'price_vnd', 'max_speed_kmh', 'range_km',
                                 'license_requirement'}
        if facets.get('attribute'):
            recommendation_fields.add(facets['attribute'])
        if facets.get('feature'):
            recommendation_fields.add('feature:' + facets['feature'])
        question = normalized(request.get('question', ''))
        if re.search(r'cho hang|giao hang|shipper|tai trong', question):
            recommendation_fields.add('payload_kg')
        if re.search(r'\bcop\b|thung hang|giao do an', question):
            recommendation_fields.add('storage_liters')
        visible = [r for r in full if r['field'] in recommendation_fields and
            (not scoped or r['entity_id'] in entities)]
    elif scoped and not broad_intent:
        visible = [r for r in full if r['entity_id'] in entities or r['entity_id'] is None]
    else:
        visible = full
    # The complete pool stays local for ID validation. Only relevant full
    # records are sent initially; unopened records remain addressable by ID.
    opened = initial_source_ids(request, catalog, docs, scoped, entities)
    feedback = None
    usage = {}
    stage, reason = ('compact', 'entity_facet_shortlist_source_index' if scoped
                     else 'facet_shortlist_source_index')
    for attempt in range(3):
        evidence = [r for r in full if r['id'] in opened]
        index = [{'id':r['id'],'entity_id':r['entity_id'],'field':r['field'],
                  'preview':r['text'][:(40 if r['field'] != 'document' else 60)],
                  'preview_only':True} for r in visible if r['id'] not in opened]
        payload = {**deepcopy(request), 'evidence':evidence,
                   'evidence_index':index,
                   'source_context':{'stage':stage,'reason':reason,
                       'index_is_not_evidence':True,
                       'full_catalog_included':len(opened.intersection(
                           {r['id'] for r in catalog})) == len(catalog),
                       'full_catalog_available':not scoped and not recommend,
                       'entity_scoped':scoped,
                       'can_expand':attempt < 2,
                       'tools_enabled':bool(tools_enabled)}}
        if attempt:
            payload['source_context']['previous_selection'] = response.get('selection')
            payload['source_context']['first_feedback'] = feedback
            if trace['stages'][-1].get('invalid_tool_request'):
                payload['source_context']['previous_tool_error'] = {
                    'reason':trace['stages'][-1]['tool_error'],
                    'available_references':list(request.get('tool_input_refs',{})),
                    'instruction':'Chỉ dùng ref đã cấp; bỏ argument chưa có ref, không tạo ref hoặc số mới.'}
        response = writer.plan_sources(payload)
        if not isinstance(response,dict):
            raise ValueError('invalid source response')
        if not tools_enabled and isinstance(response.get('selection'),dict):
            selection = response['selection']
            suppressed = selection.get('tool_requests') or []
            if suppressed:
                trace['suppressed_tool_requests'] += len(suppressed)
                selection = {**selection, 'tool_requests': []}
                if not selection.get('selected_ids'):
                    selection['status'] = 'none'
                response = {**response, 'selection': selection}
        if attempt == 0:
            feedback = deepcopy(response.get('feedback'))
        current_usage = response.get('usage') or {}
        for key,val in current_usage.items():
            if isinstance(val,(int,float)) and not isinstance(val,bool):
                usage[key] = usage.get(key,0) + val
        entry = {'stage':stage,'reason':reason,'records':len(evidence),
                 'index_records':len(payload['evidence_index']),
                 'characters':len(json.dumps(pack_source_request(payload),ensure_ascii=False)),
                 'usage':current_usage, 'selection':deepcopy(response.get('selection'))}
        trace['stages'].append(entry)
        selection = response.get('selection')
        if not isinstance(selection,dict):
            break
        raw_read = response.get('read_ids', [])
        read, discarded = [], []
        if isinstance(raw_read, list):
            for item in raw_read:
                if isinstance(item, str) and item in by_id and item not in read and len(read) < 20:
                    read.append(item)
                else:
                    discarded.append(item if isinstance(item, str) else type(item).__name__)
        else:
            discarded.append(type(raw_read).__name__)
        if discarded:
            entry['invalid_read_request'] = True
            entry['discarded_read_count'] = len(discarded)
            entry['discarded_read_ids'] = discarded[:5]
        selected = selection.get('selected_ids',[])
        selected = selected if isinstance(selected,list) else []
        need = {i for i in read + selected if isinstance(i,str) and
                i in by_id and i not in opened}
        if need:
            # A preview cannot support a factual answer. Exhaustion abstains
            # instead of exposing the entire corpus or accepting unopened IDs.
            if attempt == 2:
                trace['stop_reason'] = 'expansion_budget_exhausted'
                entry['unopened_ids'] = sorted(need)
                response['selection'] = {'status':'none','selected_ids':[],
                                         'price_query':None,'tool_requests':selection.get('tool_requests',[])}
                break
            opened.update(need)
            stage = 'targeted'
            reason = ('open_sources' if any(by_id[i]['field'] != 'document' for i in need)
                      else 'open_documents')
            entry['requested_ids'] = sorted(need)
            continue
        non_request_feedback = (isinstance(feedback,dict) and
            feedback.get('refers_to_answer') is True and feedback.get('kind') == 'accept' and
            feedback.get('has_new_request') is False)
        valid_tools = False
        if selection.get('tool_requests'):
            from tool_answers import repair_request_refs, validate_requests
            try:
                refs = request.get('tool_input_refs',{})
                repaired,_ = repair_request_refs(selection['tool_requests'],refs)
                valid_tools = bool(validate_requests(repaired,refs,request['question']))
            except (ValueError,KeyError,TypeError) as exc:
                entry['invalid_tool_request'] = True
                entry['tool_error'] = str(exc)
        if entry.get('invalid_tool_request'):
            trace['stop_reason'] = 'invalid_tool_request'
        elif selection.get('status') in {'none','related_only','out_of_scope'} and not valid_tools and not non_request_feedback:
            trace['stop_reason'] = ('invalid_read_ids_ignored' if discarded else
                                    'planner_has_no_direct_evidence')
        break
    response = {**response,'usage':usage}
    if feedback is not None:
        response['feedback'] = feedback
    response.pop('read_ids',None)
    trace['opened_ids'] = sorted(opened)
    return response,trace
