"""AI selects public evidence; code validates identities and computes prices."""
from copy import deepcopy
import math
import re
from data_source import current, value
from executor import EvidenceExecutor, ATTRIBUTES
from parse import ATTRIBUTE_PATTERNS, FEATURE_PATTERNS, budget_vnd, normalized


def evidence_pool(data):
    rows = []
    executor = EvidenceExecutor(data)
    for vehicle in data.vehicles:
        if vehicle.get('status') != 'active':
            continue
        anchor = data.fact(vehicle['name'], vehicle.get('license_requirement'), vehicle['vehicle_id'], 'catalog')
        if anchor:
            rows.append({'id': f"catalog:{vehicle['vehicle_id']}:name", 'text': anchor['text'],
                         'sources': [data.cite(s['source_id']) for s in anchor['sources']],
                         'entity_id': vehicle['vehicle_id'], 'field': 'catalog', 'conditions': [], 'number': None})
        for field in ('price_vnd', 'range_km', 'charging_hours', *ATTRIBUTES):
            found = executor._lookup(vehicle, field, [], {})
            if found:
                fact, conditions = found
                rows.append({'id': f"catalog:{vehicle['vehicle_id']}:{field}",
                             'text': fact['text'], 'sources': [data.cite(s['source_id']) for s in fact['sources']],
                             'entity_id': vehicle['vehicle_id'], 'field': field,
                             'conditions': conditions, 'number': fact.get('number')})
        variants = [('price_vnd', {'price_type': 'vehicle_without_battery'}),
                    ('charging_hours', {'charge_type': 'fast'})]
        variants.extend(('range_km', {'battery_count': value(r.get('battery_count'))})
                        for r in vehicle.get('ranges', []))
        for field, slots in variants:
            found = executor._lookup(vehicle, field, [], slots)
            if not found:
                continue
            fact, conditions = found
            if any(r['entity_id'] == vehicle['vehicle_id'] and r['field'] == field and
                   r['conditions'] == conditions for r in rows):
                continue
            rows.append({'id': f"catalog:{vehicle['vehicle_id']}:{field}:variant:{len(rows)}",
                         'text': fact['text'], 'sources': [data.cite(s['source_id']) for s in fact['sources']],
                         'entity_id': vehicle['vehicle_id'], 'field': field,
                         'conditions': conditions, 'number': fact.get('number')})
    # Keep feature records after all legacy catalog variants. Variant IDs use
    # len(rows), so inserting features earlier would invalidate saved FAQ IDs.
    for vehicle in data.vehicles:
        if vehicle.get('status') != 'active':
            continue
        for feature in vehicle.get('features', {}):
            fact = data.feature_fact(vehicle, feature)
            if fact:
                rows.append({'id': f"catalog:{vehicle['vehicle_id']}:feature:{feature}",
                             'text': fact['text'],
                             'sources': [data.cite(s['source_id']) for s in fact['sources']],
                             'entity_id': vehicle['vehicle_id'], 'field': f'feature:{feature}',
                             'conditions': [], 'number': None})
        properties = (
            ('colors', vehicle.get('colors'),
             lambda value: f"{vehicle['name']}: màu được liệt kê trong catalog: {', '.join(value)}."),
            ('license_requirement', vehicle.get('license_requirement'),
             lambda value: f"{vehicle['name']}: phân loại yêu cầu bằng lái trong catalog: {value}. Cần kiểm quy định và tuổi áp dụng hiện hành."),
            ('battery_installation', vehicle.get('battery_system', {}).get('installation'),
             lambda value: f"{vehicle['name']}: cách lắp pin theo catalog: {value}."),
            ('battery_swap_supported', vehicle.get('battery_system', {}).get('battery_swap_supported'),
             lambda value: f"{vehicle['name']}: hỗ trợ dịch vụ đổi pin theo catalog: {'có' if value else 'không'}."),
        )
        for field, source_field, describe in properties:
            property_value = value(source_field)
            if property_value is None or (field == 'colors' and
                    (not isinstance(property_value, list) or
                     not all(isinstance(item, str) for item in property_value))):
                continue
            fact = data.fact(describe(property_value), source_field,
                             vehicle['vehicle_id'], field)
            if fact:
                rows.append({'id': f"catalog:{vehicle['vehicle_id']}:{field}",
                             'text': fact['text'],
                             'sources': [data.cite(s['source_id']) for s in fact['sources']],
                             'entity_id': vehicle['vehicle_id'], 'field': field,
                             'conditions': [], 'number': None})
    for policy in data.policies:
        if (policy.get('policy_type') != 'battery_rental' or
                not current(policy.get('effective_from'), policy.get('effective_to'))):
            continue
        fees = policy.get('monthly_fees_vnd') or {}
        source_ids = [source_id for source_id in policy.get('source_refs', [])
                      if source_id in data.sources]
        if not fees or not source_ids:
            continue
        fees_text = '; '.join(f"{count} pin: {amount:,.0f} VNĐ/tháng"
                              for count, amount in sorted(fees.items())
                              if isinstance(amount, (int, float)))
        rows.append({'id': f"policy:{policy['policy_id']}",
                     'text': (f"Phí thuê pin theo chính sách {policy['policy_id']} "
                              f"(chỉ áp dụng cho xe xác nhận hỗ trợ thuê pin): {fees_text}. "
                              "Giá mua xe và phí thuê pin là hai khoản khác nhau."),
                     'sources': [data.cite(source_id) for source_id in source_ids],
                     'entity_id': None, 'field': 'policy:rental',
                     'conditions': [{'field': 'battery_rental_supported',
                                     'operator': '=', 'value': True, 'unit': None}],
                     'number': None})
    for row in data.rag:
        vehicle = data.by_id.get(row.get('vehicle_id'))
        if not current(row.get('effective_from'), row.get('effective_to')):
            continue
        if row.get('requires_capability') and (not vehicle or any(
                value(vehicle.get('battery_system', {}).get(k)) != v
                for k, v in row['requires_capability'].items())):
            continue
        sources = [data.cite(s, row.get('evidence_level')) for s in row.get('source_ids', [])
                   if s in data.sources]
        if sources and row.get('text'):
            rows.append({'id': 'document:' + row['chunk_id'], 'text': row['text'],
                         'sources': sources, 'entity_id': row.get('vehicle_id'),
                         'field': 'document', 'conditions': [], 'number': None})
    return rows


def feature_coverage(data, feature):
    """Read the known feature field and live RAG text before declaring a gap."""
    pattern = FEATURE_PATTERNS.get(feature)
    if not pattern:
        return None
    rows = evidence_pool(data)
    facts = [row for row in rows if row['field'] == f'feature:{feature}']
    positive = {vehicle['vehicle_id'] for vehicle in data.vehicles
                if vehicle.get('status') == 'active' and
                vehicle.get('features', {}).get(feature, {}).get('status') == 'supported'}
    negative = {vehicle['vehicle_id'] for vehicle in data.vehicles
                if vehicle.get('status') == 'active' and
                vehicle.get('features', {}).get(feature, {}).get('status') == 'not_supported'}
    documents = [row for row in rows if row['field'] == 'document']
    mentions = [row['id'] for row in documents
                if re.search(pattern, normalized(row['text']))]
    return {'feature': feature, 'fact_ids': [row['id'] for row in facts],
            'positive_fact_ids': [row['id'] for row in facts if row['entity_id'] in positive],
            'negative_fact_ids': [row['id'] for row in facts if row['entity_id'] in negative],
            'document_ids': mentions, 'checked_documents': len(documents),
            'checked_vehicles': sum(vehicle.get('status') == 'active'
                                    for vehicle in data.vehicles)}


def exact_vehicle_property(data, slots):
    """Recover one sourced structured fact when AI selected the wrong source."""
    entities = slots.get('explicit_vehicles') or []
    if (len(entities) != 1 or slots.get('budget_vnd') is not None or
            (slots.get('feature') and slots.get('attribute'))):
        return None
    field = (f"feature:{slots['feature']}" if slots.get('feature') else
             slots.get('attribute'))
    if not field:
        return None
    matches = [row for row in evidence_pool(data)
               if row['entity_id'] == entities[0] and row['field'] == field]
    return matches[0] if len(matches) == 1 else None


def structured_question_facts(data, message, slots, intent):
    """Select explicit catalog facts by field and conditions after Jev routing.

    This uses Data v4 records, never benchmark questions or answer strings.
    Advisory questions with a daily distance stay in the recommendation path.
    """
    entities = slots.get('explicit_vehicles') or []
    if (not 1 <= len(entities) <= 3 or slots.get('feature') or
            intent not in {'vehicle_info', 'compare_vehicles', 'recommend_vehicle',
                           'battery_policy'}):
        return None
    q = normalized(message)
    field = slots.get('attribute')
    if not field:
        if re.search(r'\bgia\b|tien mua|re hon|dat hon|tiet kiem tien mua|\d+(?:[.,]\d+)?\s*trieu.{0,30}\bpin\b', q):
            field = 'price_vnd'
        elif re.search(r'tam hoat dong|quang duong|di duoc bao xa|chay duoc bao xa|moi lan sac', q) or (
                slots.get('daily_km') is not None or slots.get('trip_km') is not None or
                slots.get('battery_count') is not None and re.search(r'\b\d+\s*km\b', q)):
            field = 'range_km'
    if field is None or field.startswith('feature:'):
        return None
    if field == 'price_vnd' and (slots.get('price_context') != 'catalog_purchase'
                                 or slots.get('location')):
        return None
    pool = evidence_pool(data)
    selected = []
    ask_price_options = bool(field == 'price_vnd' and
        (slots.get('compare_price_options') or slots.get('quoted_amount_vnd') is not None))
    for entity in entities:
        matches = [row for row in pool if row['entity_id'] == entity and row['field'] == field]
        if field == 'price_vnd' and not ask_price_options:
            price_type = slots.get('price_type')
            desired = ('vehicle_without_battery' if price_type == 'vehicle_without_battery'
                       else 'purchase_with_battery')
            matches = [row for row in matches if any(
                condition['field'] == 'price_type' and condition['value'] == desired
                for condition in row['conditions'])]
        mentioned_counts = re.findall(r'\b\d+\s*pin\b', q)
        if (field == 'range_km' and slots.get('battery_count') is not None and
                len(mentioned_counts) <= 1):
            matches = [row for row in matches if any(
                condition['field'] == 'battery_count' and
                condition['value'] == slots['battery_count']
                for condition in row['conditions'])]
        if not matches:
            return None
        selected.extend(matches)
        if field != 'price_vnd' and slots.get('budget_vnd') is not None:
            selected.extend(row for row in pool
                            if row['id'] == f'catalog:{entity}:price_vnd')
    return selected if len(selected) <= 20 else None


def attribute_shortlist(data, slots, intent):
    """Build a small factual shortlist for a requested attribute/feature."""
    if intent != 'recommend_vehicle' or slots.get('explicit_vehicles'):
        return None
    field = slots.get('attribute')
    feature = slots.get('feature')
    q = slots.get('normalized_message', '')
    range_floor = re.search(r'\b(tren|hon|it nhat|toi thieu)\s*(\d+(?:[.,]\d+)?)\s*km\b', q)
    if field == 'range_km' and not range_floor:
        return None
    if field not in {'seat_height_mm', 'storage_liters', 'payload_kg', 'range_km'} and not feature:
        return None
    pool = evidence_pool(data)
    by_entity = {}
    for row in pool:
        if row.get('entity_id') and row['field'] != 'document':
            by_entity.setdefault(row['entity_id'], {}).setdefault(row['field'], []).append(row)
    candidates = []
    for vehicle in data.vehicles:
        if vehicle.get('status') != 'active':
            continue
        entity = vehicle['vehicle_id']
        fields = by_entity.get(entity, {})
        if 'catalog' not in fields or 'price_vnd' not in fields:
            continue
        if feature:
            if vehicle.get('features', {}).get(feature, {}).get('status') != 'supported':
                continue
            wanted = fields.get('feature:' + feature, [])[:1]
        else:
            wanted = fields.get(field, [])
            if field == 'range_km':
                floor = float(range_floor.group(2).replace(',', '.'))
                strict = range_floor.group(1) in {'tren', 'hon'}
                wanted = [row for row in wanted if
                    isinstance(row.get('number'), (int, float)) and
                    (row['number'] > floor if strict else row['number'] >= floor) and
                    (slots.get('battery_count') is None or any(
                        condition['field'] == 'battery_count' and
                        condition['value'] == slots['battery_count']
                        for condition in row['conditions']))]
            wanted = wanted[:1]
        if not wanted:
            continue
        if (slots.get('student') or re.search(r'\b(?:hoc sinh|di hoc)\b',
                slots.get('normalized_message', ''))) and value(vehicle.get('license_requirement')) != 'not_required':
            continue
        price = [r for r in fields['price_vnd'] if r['id'] == f'catalog:{entity}:price_vnd'][:1]
        if not price:
            continue
        if slots.get('budget_vnd') is not None and price[0]['number'] > slots['budget_vnd']:
            continue
        candidates.append((vehicle, fields['catalog'][:1] + price + wanted,
                           wanted[0].get('number')))
    if not candidates:
        return None
    if field == 'seat_height_mm':
        candidates.sort(key=lambda item: (item[2] is None, item[2] or float('inf')))
    elif field in {'storage_liters', 'payload_kg'}:
        candidates.sort(key=lambda item: (item[2] is None, -(item[2] or 0)))
    else:
        candidates.sort(key=lambda item: item[1][1]['number'])
    return [row for _, rows, _ in candidates[:3] for row in rows]


def battery_chemistry_summary(data, slots, intent):
    """Summarize sourced chemistry values when the question names no model."""
    if (slots.get('attribute') != 'chemistry' or slots.get('explicit_vehicles') or
            intent not in {'vehicle_info', 'battery_policy'}):
        return None
    rows = [row for row in evidence_pool(data) if row['field'] == 'chemistry']
    groups = {}
    for row in rows:
        vehicle = data.by_id.get(row.get('entity_id'))
        chemistry = value((vehicle or {}).get('battery_system', {}).get('chemistry'))
        if not isinstance(chemistry, str) or not chemistry.strip():
            continue
        groups.setdefault(chemistry, []).append(row)
    if not groups:
        return None
    summaries = []
    for chemistry, matches in sorted(groups.items()):
        models = sorted({data.by_id[row['entity_id']]['name'] for row in matches})
        label = {'lead_acid': 'ắc quy chì'}.get(chemistry, chemistry)
        summaries.append({
            'id': matches[0]['id'],
            'text': f"Data v4 ghi nhận dòng pin {label}; ví dụ mẫu {models[0]}.",
            'sources': matches[0].get('sources', []),
            'entity_id': None, 'field': 'chemistry_summary',
            'conditions': [], 'number': None,
        })
    return summaries


def computed_price_items(records, slots, data):
    """Explain a price comparison using only compatible catalog offers."""
    prices = [row for row in records if row['field'] == 'price_vnd' and
              isinstance(row.get('number'), (int, float))]
    if not prices or len(prices) != len(records):
        return None
    if (len(prices) == 2 and prices[0]['entity_id'] == prices[1]['entity_id'] and
            slots.get('compare_price_options')):
        by_type = {next((c['value'] for c in row['conditions']
                         if c['field'] == 'price_type'), None): row for row in prices}
        with_pin = by_type.get('purchase_with_battery')
        without_pin = by_type.get('vehicle_without_battery')
        if with_pin and without_pin:
            name = data.by_id[with_pin['entity_id']]['name']
            text = (f"{name}: giá mua kèm pin {with_pin['number']:,.0f} VNĐ; "
                    f"giá xe chưa gồm pin {without_pin['number']:,.0f} VNĐ.")
            quoted = budget_vnd(slots.get('normalized_message', ''))
            if quoted == without_pin['number']:
                text += f" Mức {quoted:,.0f} VNĐ bạn hỏi là giá chưa gồm pin."
            elif quoted == with_pin['number']:
                text += f" Mức {quoted:,.0f} VNĐ bạn hỏi là giá kèm pin."
            sources = list({s['source_id']: s for row in prices for s in row['sources']}.values())
            return [{'text': text, 'sources': sources}]
    price_types = {next((c['value'] for c in row['conditions']
                         if c['field'] == 'price_type'), None) for row in prices}
    if len(price_types) != 1:
        return None
    kind = ('giá xe chưa gồm pin' if 'vehicle_without_battery' in price_types
            else 'giá mua kèm pin')
    if len(prices) == 2 and prices[0]['entity_id'] != prices[1]['entity_id']:
        low, high = sorted(prices, key=lambda row: row['number'])
        name_low = data.by_id[low['entity_id']]['name']
        name_high = data.by_id[high['entity_id']]['name']
        text = (f"{kind.capitalize()}: {name_low} {low['number']:,.0f} VNĐ; "
                f"{name_high} {high['number']:,.0f} VNĐ. "
                f"{name_low} thấp hơn {name_high} {high['number']-low['number']:,.0f} VNĐ.")
        sources = list({s['source_id']: s for row in prices for s in row['sources']}.values())
        return [{'text': text, 'sources': sources}]
    budget = slots.get('budget_vnd')
    if len(prices) == 1 and budget is not None:
        row = prices[0]
        name = data.by_id[row['entity_id']]['name']
        relation = ('không vượt' if row['number'] <= budget else 'vượt')
        text = (f"{name}: {kind} {row['number']:,.0f} VNĐ; "
                f"{relation} mức {budget:,.0f} VNĐ bạn nêu. "
                "Đây là giá catalog, chưa gồm phí địa phương nếu có.")
        return [{'text': text, 'sources': row['sources']}]
    return None


def computed_capacity_items(records, slots):
    """Compare a user-provided travel/load requirement with one matching fact."""
    if len(records) != 1:
        return None
    row = records[0]
    field = row['field']
    target = ((slots.get('daily_km') or slots.get('trip_km')) if field == 'range_km' else
              slots.get('payload_requirement_kg') if field == 'payload_kg' else None)
    if target is None or not isinstance(row.get('number'), (int, float)):
        return None
    target_display = f'{target:g}'
    if field == 'range_km':
        relation = ('cao hơn hoặc bằng' if row['number'] >= target else 'thấp hơn')
        text = (f"{row['text'].rstrip('. ')}. Mức công bố {relation} nhu cầu {target_display} km. "
                f"Đây là tầm hoạt động công bố, không bảo đảm xe chạy đủ "
                f"{target_display} km trong điều kiện thực tế.")
    else:
        if target > row['number']:
            text = (f"{row['text'].rstrip('. ')}. Khối lượng {target_display} kg bạn nêu đã vượt "
                    f"mức tải trọng công bố {row['number']:g} kg; không nên coi xe đáp ứng yêu cầu này.")
        elif slots.get('payload_is_total'):
            text = (f"{row['text'].rstrip('. ')}. Tổng người và hàng {target_display} kg bạn nêu "
                    f"chưa vượt mức {row['number']:g} kg; còn phải tính phụ kiện "
                    "và cách xếp hàng trước khi sử dụng.")
        else:
            text = (f"{row['text'].rstrip('. ')}. Mức {target_display} kg bạn nêu chưa rõ đã gồm người "
                    "và phụ kiện; chưa thể kết luận xe chở phù hợp.")
    return [{'text': text, 'sources': row['sources']}]


def computed_color_budget_items(records, slots, message, data):
    """Join a catalog color and with-battery price for one named model."""
    if len(records) != 2 or slots.get('budget_vnd') is None:
        return None
    color_row = next((row for row in records if row['field'] == 'colors'), None)
    price_row = next((row for row in records if row['field'] == 'price_vnd'), None)
    if (not color_row or not price_row or
            color_row['entity_id'] != price_row['entity_id'] or
            price_row['id'] != f"catalog:{color_row['entity_id']}:price_vnd" or
            price_row.get('number') is None):
        return None
    vehicle = data.by_id[color_row['entity_id']]
    colors = value(vehicle.get('colors')) or []
    mentioned = [color for color in colors if normalized(color) in normalized(message)]
    if len(mentioned) != 1:
        return None
    budget = slots['budget_vnd']
    relation = ('trong' if price_row['number'] < budget else
                'bằng' if price_row['number'] == budget else 'vượt')
    text = (f"Theo catalog, {vehicle['name']} có màu {mentioned[0]}, giá mua kèm pin "
            f"{price_row['number']:,.0f} VNĐ, {relation} mức {budget:,.0f} VNĐ bạn nêu. "
            "Cần xác nhận tồn kho màu tại điểm bán.")
    sources = list({s['source_id']: s for row in records for s in row['sources']}.values())
    return [{'text': text, 'sources': sources}]


def curated_evidence_pool(data):
    """Small structured facts used to replay explicitly curated FAQ entries.

    These records are kept out of the normal AI source prompt. Each is rebuilt
    from Data v4 and its registered provenance whenever a cached answer is used.
    """
    rows = []
    for vehicle in data.vehicles:
        if vehicle.get('status') != 'active':
            continue
        vehicle_id = vehicle['vehicle_id']

        def append(kind, fact):
            if fact:
                rows.append({'id': f'curated:{vehicle_id}:{kind}', 'text': fact['text'],
                             'sources': fact['sources'], 'entity_id': vehicle_id,
                             'field': kind, 'conditions': [], 'number': None})

        charger_input = vehicle.get('charging', {}).get('charger_input')
        if value(charger_input) is not None:
            append('charger_input', data.fact(
                f"{vehicle['name']}: đầu vào bộ sạc {value(charger_input)}.",
                charger_input, vehicle_id, 'charger_input'))
        supported = []
        for feature in vehicle.get('features', {}):
            fact = data.feature_fact(vehicle, feature)
            if fact and fact['text'].startswith(f"{vehicle['name']}: có "):
                supported.append(fact)
        if supported:
            sources = list({s['source_id']: s for fact in supported
                            for s in fact['sources']}.values())
            append('features_verified', {
                'text': 'Các tiện ích đã xác minh của ' + vehicle['name'] + ': ' +
                        '; '.join(fact['text'].split(': ', 1)[1].rstrip('.') for fact in supported) + '.',
                'sources': sources})
        append('warranty', data.policy_fact('warranty', vehicle))
        append('rental', data.policy_fact('rental', vehicle))
        append('swap_support', data.policy_fact('swap_support', vehicle))
    return rows


def select(proposal, rows, message):
    if not isinstance(proposal, dict) or set(proposal) != {'status', 'selected_ids', 'price_query', 'tool_requests'}:
        raise ValueError('invalid source plan shape')
    if proposal['status'] not in {'direct', 'related_only', 'none', 'out_of_scope'}:
        raise ValueError('invalid source plan status')
    ids = proposal['selected_ids']
    by_id = {r['id']: r for r in rows}
    if not isinstance(ids, list):
        raise ValueError('selected_ids must be a list')
    if len(ids) > 20:
        raise ValueError('too many evidence identities (maximum 20)')
    if any(not isinstance(i, str) for i in ids):
        raise ValueError('evidence identity must be a string')
    if any(i not in by_id for i in ids):
        raise ValueError('unknown evidence identity')
    if len(set(ids)) != len(ids):
        raise ValueError('duplicate evidence identity')
    selected = [deepcopy(by_id[i]) for i in ids]
    query = proposal['price_query']
    if query is not None:
        if not isinstance(query, dict) or set(query) != {'mode', 'value', 'raw_span', 'entity_ids'}:
            raise ValueError('invalid price tool arguments')
        mode, amount = query['mode'], query['value']
        if mode not in {'nearest', 'minimum', 'maximum', '<', '<=', '>', '>='}:
            raise ValueError('unsupported price operation')
        if mode not in {'minimum', 'maximum'}:
            span = query['raw_span']
            if (not isinstance(span, str) or not span or span not in message or isinstance(amount, bool)
                    or not isinstance(amount, int) or amount <= 0 or budget_vnd(span) != amount
                    or re.search(r'[-−–]\s*\d', span)):
                raise ValueError('price target not grounded in question')
        elif amount is not None or query['raw_span'] is not None:
            raise ValueError('extremum does not take a target')
        entities = query['entity_ids']
        known = {r['entity_id'] for r in rows if r['entity_id']}
        if not isinstance(entities, list) or any(e not in known for e in entities):
            raise ValueError('unknown price tool entity')
        prices = [deepcopy(r) for r in rows if r['id'] == f"catalog:{r['entity_id']}:price_vnd" and
                  (not entities or r['entity_id'] in entities) and
                  isinstance(r['number'], (int, float)) and not isinstance(r['number'], bool) and
                  math.isfinite(r['number']) and r['number'] > 0 and
                  all(c['value'] == 'national' for c in r['conditions'] if c['field'] == 'location')]
        if mode == 'nearest':
            prices.sort(key=lambda r: (abs(r['number'] - amount), r['number'], r['id']))
            prices = prices[:5]
        elif mode in {'minimum', 'maximum'}:
            if prices:
                target = (min if mode == 'minimum' else max)(r['number'] for r in prices)
                prices = [r for r in prices if r['number'] == target]
        else:
            from executor import OPS
            prices = [r for r in prices if OPS[mode](r['number'], amount)]
            prices.sort(key=lambda r: (r['number'], r['id']))
        # Price selection belongs entirely to the numeric tool, not AI-picked price rows.
        priced_entities = {r['entity_id'] for r in prices}
        selected = [r for r in selected if r['field'] not in {'price_vnd', 'catalog'} and
                    (r['entity_id'] is None or r['entity_id'] in priced_entities)] + prices
    if proposal['status'] in {'none', 'out_of_scope'} and selected:
        raise ValueError('evidence/status mismatch')
    if proposal['status'] in {'direct', 'related_only'} and not selected and not proposal['tool_requests']:
        raise ValueError('answer without evidence')
    return selected


def validate_scope(proposal, records, data, slots):
    """Check explicit entities/conditions without guessing the semantic topic.

    Source existence alone does not prove that its battery, region or charging
    conditions answer the current question. Retain mismatched facts only as
    labelled related information and prevent their admission to the FAQ.
    """
    mismatches = []
    entities = set(slots.get('explicit_vehicles') or [])
    executor = EvidenceExecutor(data)
    for record in records:
        if entities and record['entity_id'] and record['entity_id'] not in entities:
            mismatches.append({'id': record['id'], 'reason': 'different_vehicle'})
            continue
        field = record['field']
        if field not in {'price_vnd', 'range_km', 'charging_hours'}:
            continue
        # An omitted condition permits multiple explicitly labelled offers or
        # configurations. It does not assert the default as an exclusive choice.
        actual = {c['field']: c['value'] for c in record['conditions']}
        requested = dict(slots)
        if field == 'price_vnd' and slots.get('compare_price_options'):
            requested['price_type'] = actual.get('price_type')
        if field == 'range_km' and slots.get('compare_battery_options'):
            requested['battery_count'] = actual.get('battery_count')
        for name in ({'price_vnd': ('price_type',), 'range_km': ('battery_count',),
                      'charging_hours': ('charge_type',)}[field]):
            if requested.get(name) in (None, 'unspecified') and name in actual:
                requested[name] = actual[name]
        conditions = ([{'field': 'battery_count', 'operator': '=', 'value': requested['battery_count'],
                        'unit': 'count'}] if requested.get('battery_count') is not None else [])
        expected = executor._lookup(data.by_id[record['entity_id']], field, conditions, requested)
        if not expected or expected[0]['text'] != record['text'] or expected[1] != record['conditions']:
            mismatches.append({'id': record['id'], 'reason': 'different_source_conditions'})
    result = deepcopy(proposal)
    if mismatches and result['status'] == 'direct':
        result['status'] = 'related_only'
    return result, {'valid': not mismatches, 'mismatches': mismatches}


def classify_related(records, slots, scope_check):
    """Split an incomplete source plan without claiming absence from the catalog.

    Irrelevant requires a provable entity/structured-field mismatch. Text that
    lacks a known phrase stays uncertain because a synonym may be unrecognized.
    """
    if not records:
        return 'uncertain', 'no_selected_evidence'
    mismatches = {item['id']: item['reason'] for item in scope_check['mismatches']}
    if all(mismatches.get(row['id']) == 'different_vehicle' for row in records):
        return 'irrelevant', 'selected_sources_are_different_vehicles'
    if mismatches:
        return 'uncertain', 'source_conditions_do_not_match'
    field = slots.get('attribute')
    feature = slots.get('feature')
    if not field and not feature:
        return 'related_only', 'no_explicit_property'
    if field and any(row['field'] == field for row in records):
        return 'related_only', 'matching_structured_field'
    patterns = [pattern for pattern in (ATTRIBUTE_PATTERNS.get(field),
                                        FEATURE_PATTERNS.get(feature)) if pattern]
    if any(re.search(pattern, normalized(row['text']))
           for row in records for pattern in patterns):
        return 'related_only', 'property_mentioned_in_source'
    if all(row['field'] != 'document' for row in records):
        return 'irrelevant', 'structured_fields_do_not_match_property'
    return 'uncertain', 'property_not_confirmed_in_selected_text'


def related_document_items(message, records, limit=2, corpus=None):
    """Show AI-selected background only when a query phrase occurs in it.

    This is supporting context, never proof of the requested model-specific or
    comparative claim. Requiring a content phrase avoids showing a rental note
    for a replacement-price question merely because both mention a battery.
    """
    stop = {'xe', 'nao', 'co', 'khong', 'la', 'cua', 'toi', 'em', 'minh',
            'bao', 'nhieu', 'cho', 'voi', 'duoc', 'va', 'mot', 'nhung',
            've', 'the', 'tot', 'nhat', 'pin'}
    words = [word for word in re.findall(r'[a-z0-9]+', normalized(message))
             if word not in stop]
    phrases = {' '.join(pair) for pair in zip(words, words[1:])}
    if not phrases:
        return []
    documents = [normalized(row['text']) for row in (corpus or records)
                 if row['field'] == 'document']
    frequencies = {phrase: sum(bool(re.search(r'(?<!\w)' + re.escape(phrase) +
                                              r'(?!\w)', doc)) for doc in documents)
                   for phrase in phrases}
    positive = [count for count in frequencies.values() if count]
    if not positive:
        return []
    rarest = min(positive)
    anchors = {phrase for phrase, count in frequencies.items() if count == rarest}
    items = []
    for row in records:
        if row['field'] != 'document':
            continue
        clean = '\n'.join(line.strip() for line in row['text'].splitlines()
                          if line.strip() and not line.lstrip().startswith('#'))
        normalized_text = normalized(clean)
        if not clean or not any(re.search(r'(?<!\w)' + re.escape(phrase) +
                                       r'(?!\w)', normalized_text) for phrase in anchors):
            continue
        items.append({'id': row['id'], 'text': clean, 'sources': row['sources']})
        if len(items) >= limit:
            break
    return items


def answer_items(proposal, selected):
    status, query = proposal['status'], proposal['price_query']
    items = []
    if status == 'out_of_scope':
        return [{'text': 'Mình hỗ trợ thông tin và tư vấn xe trong dữ liệu P-148.', 'sources': []}]
    if status == 'none':
        return [{'text': 'Dữ liệu hiện có chưa đủ để trả lời câu hỏi này.', 'sources': []}]
    if status == 'related_only':
        items.append({'text': 'Dưới đây chỉ là thông tin liên quan; chưa đủ dữ liệu để kết luận trực tiếp cho yêu cầu của bạn.', 'sources': []})
    if query:
        label = ('Các mẫu có giá gần mức bạn nêu nhất, xếp theo độ chênh lệch giá; không hiểu mức này là trần ngân sách.'
                 if query['mode'] == 'nearest' else 'Kết quả theo giá có nguồn trong catalog, không phải toàn thị trường.')
        items.append({'text': label, 'sources': []})
    items.extend({'text': r['text'], 'sources': r['sources']} for r in selected)
    return items


def source_fallback_items(items):
    """Present verified source text cleanly when the writer is rejected."""
    result = []
    if any(item.get('sources') for item in items):
        result.append({'text': 'Mình chưa thể diễn đạt lại gọn; dưới đây là thông tin đã đối chiếu từ nguồn:',
                       'sources': []})
    for item in items:
        lines = []
        for line in item.get('text', '').splitlines():
            stripped = line.strip()
            if not stripped or stripped.casefold() == 'thông tin nguồn':
                continue
            if stripped.startswith('#'):
                title = stripped.lstrip('#').strip()
                if title.casefold() == 'thông tin nguồn':
                    continue
                lines.append(title.replace(': ', ' — ', 1))
            else:
                lines.append(line.rstrip())
        text = '\n'.join(lines).strip()
        if text:
            result.append({'text': text, 'sources': deepcopy(item.get('sources') or [])})
    return result
