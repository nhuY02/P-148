"""Versioned tool plans: models select references; code owns values and math."""
from copy import deepcopy
import json
from pathlib import Path
import re
import sys

from data_source import fold, value, current

# Standalone CLI starts with lab/ on sys.path. Import the actual shared tools.
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from src.tools.vehicle_compare import compare_vehicles
from src.tools.cost_calculator import calculate_operating_cost
from src.tools.installment_calculator import calculate_installment

VERSION = '18.1'
FIELDS = {
    'compare_vehicles': {'vehicle_ids'},
    'calculate_operating_cost': {'vehicle_id', 'configuration_id', 'daily_distance_km',
        'charging_mode', 'electricity_price_vnd_per_kwh', 'gasoline_price_vnd_per_liter',
        'gas_consumption_l_per_100km', 'days_per_month'},
    'calculate_installment': {'vehicle_id', 'vehicle_price_vnd', 'down_payment_vnd',
        'months', 'annual_interest_rate_percent'},
}
REQUIRED = {
    'compare_vehicles': {'vehicle_ids'},
    'calculate_operating_cost': FIELDS['calculate_operating_cost'],
    'calculate_installment': {'down_payment_vnd', 'months', 'annual_interest_rate_percent'},
}

TOOL_PURPOSES = {
    'compare_vehicles': {
        'purpose': 'So sánh thông số/catalog giữa các xe được nêu; giữ xe đã biết khi xe khác chưa có trong catalog.',
        'call_when': 'Người dùng yêu cầu so sánh xe hoặc hỏi chênh lệch giá, tầm hoạt động, tốc độ hay thời gian sạc.',
        'required_for_attempt': ['vehicle_ids'],
        'incomplete_inputs': 'Vẫn gọi với danh sách xe đã biết và unresolved_mentions cho tên chưa nhận diện; code trả partial/no_evidence.',
    },
    'calculate_operating_cost': {
        'purpose': 'Tính kịch bản chi phí năng lượng xe điện so với xe xăng tham chiếu.',
        'call_when': 'Người dùng yêu cầu tính/so sánh tiền điện, tiền xăng, chi phí đi lại hoặc khoản tiết kiệm theo quãng đường.',
        'required_for_attempt': [],
        'incomplete_inputs': 'Vẫn gọi kể cả khi chưa biết xe hoặc thiếu mọi tham số; gửi các reference hiện có, có thể để arguments rỗng. Code trả needs_info và nêu đầu vào còn thiếu.',
    },
    'calculate_installment': {
        'purpose': 'Mô phỏng khoản vay mua xe theo công thức niên kim; không xét duyệt tín dụng.',
        'call_when': 'Người dùng yêu cầu tính tiền góp/trả góp hoặc mô phỏng vay cho xe.',
        'required_for_attempt': ['vehicle_id hoặc vehicle_price_vnd'],
        'incomplete_inputs': 'Vẫn gọi khi có yêu cầu trả góp, kể cả khi chưa có xe hoặc tham số; gửi mọi reference hiện có, có thể để arguments rỗng. Code trả needs_info cho phần thiếu.',
    },
}


def planner_tool_contract():
    """Describe tool intent and reference-only input rules for source planners."""
    return {name: {**TOOL_PURPOSES[name],
                   'accepted_argument_fields': sorted(FIELDS[name]),
                   'required_for_complete_result': sorted(REQUIRED[name]),
                   'arguments_must_reference_tool_input_refs': True}
            for name in FIELDS}


def repair_request_refs(requests, refs):
    """Repair only a wrong reference ID when exactly one typed ref can match."""
    repaired = deepcopy(requests)
    changes = []
    if not isinstance(repaired, list):
        return repaired, changes
    for req in repaired:
        if not isinstance(req, dict) or req.get('tool_name') not in FIELDS:
            continue
        args = req.get('arguments')
        if not isinstance(args, dict):
            continue
        for field, ref_id in list(args.items()):
            ref = refs.get(ref_id) if isinstance(ref_id, str) else None
            if ref and ref.get('field') == field:
                continue
            candidates = [key for key, value_ref in refs.items()
                          if value_ref.get('field') == field]
            if len(candidates) == 1:
                args[field] = candidates[0]
                changes.append({'field': field, 'reason': 'unique_typed_reference'})
    return repaired, changes


def inputs_for(message, data, slots, previous=None):
    """Finite, independently typed references. Regex verifies units, not intent."""
    refs = {k: deepcopy(v) for k, v in (previous or {}).items()}
    refs = {'session:' + v['field']: {**v, 'original_origin': v.get('original_origin', v['origin']),
                                    'origin': 'session'} for v in refs.values()}
    q = fold(message)
    numeric_patterns = {
        'daily_distance_km': r'(-?\d+(?:[.,]\d+)?)\s*km\s*(?:/|moi\s*)\s*(?:ngay|day)',
        'days_per_month': r'(-?\d+)\s*ngay\s*(?:/|moi\s*)\s*thang',
        'electricity_price_vnd_per_kwh': r'(-?\d+(?:[.,]\d+)?)\s*(?:vnd|dong|d)\s*/\s*kwh',
        'gasoline_price_vnd_per_liter': r'(-?\d+(?:[.,]\d+)?)\s*(?:vnd|dong|d)\s*/\s*(?:lit|l)\b',
        'gas_consumption_l_per_100km': r'(-?\d+(?:[.,]\d+)?)\s*(?:lit|l)\s*/\s*100\s*km',
        'months': r'(-?\d+)\s*thang\b',
        'annual_interest_rate_percent': r'(-?\d+(?:[.,]\d+)?)\s*%\s*(?:/\s*nam|moi\s*nam|nam)',
        'down_payment_vnd': r'tra\s*truoc\s*(-?\d+(?:[.,]\d+)?)\s*(trieu|tr|vnd|dong)\b',
        'vehicle_price_vnd': r'gia\s*(?:xe\s*)?(-?\d+(?:[.,]\d+)?)\s*(trieu|tr|vnd|dong)\b',
    }
    for field, pattern in numeric_patterns.items():
        matches = list(re.finditer(pattern, q))
        if len(matches) != 1:
            if matches:
                refs = {k: v for k, v in refs.items() if v['field'] != field}
            continue
        m = matches[0]
        n = float(m[1].replace(',', '.'))
        if field.endswith('_vnd') and m[2] in {'trieu', 'tr'}:
            n *= 1_000_000
        if field in {'months', 'days_per_month'}:
            n = int(n)
        refs = {k: v for k, v in refs.items() if v['field'] != field}
        refs['current:' + field] = {'field': field, 'value': n, 'origin': 'user_input',
                                   'raw_span': message[m.start():m.end()]}
    for field, choices in {
        'charging_mode': {'home': r'sac (?:tai )?nha', 'public': r'sac cong cong'},
        'configuration_id': {'one_battery': r'\b1 pin\b', 'two_batteries': r'\b2 pin\b'},
    }.items():
        found = [(v, re.search(p, q)) for v, p in choices.items() if re.search(p, q)]
        if found:
            refs = {k: v for k, v in refs.items() if v['field'] != field}
        if len(found) == 1:
            v, m = found[0]
            refs['current:' + field] = {'field': field, 'value': v, 'origin': 'user_input',
                                       'raw_span': message[m.start():m.end()]}
    explicit = slots.get('explicit_vehicles', [])
    old_ids = next((v['value'] for v in refs.values() if v['field'] == 'vehicle_ids'), [])
    old_id = next((v['value'] for v in refs.values() if v['field'] == 'vehicle_id'), None)
    if explicit and explicit != (old_ids or ([old_id] if old_id else [])):
        refs = {k: v for k, v in refs.items() if not (
            v['origin'] == 'session' and v['field'] in {'vehicle_price_vnd', 'configuration_id'})}
    ids = explicit or ([] if slots.get('unresolved_vehicle') else slots.get('vehicles', []))
    refs = {k: v for k, v in refs.items() if v['field'] not in {'vehicle_id', 'vehicle_ids'}}
    entity_origin = 'session' if slots.get('vehicle_scope_origin') == 'session' else 'catalog_mentions'
    refs['entities'] = {'field': 'vehicle_ids', 'value': ids, 'origin': entity_origin}
    if len(ids) == 1:
        refs['entity'] = {'field': 'vehicle_id', 'value': ids[0], 'origin': entity_origin}
    return refs


def validate_requests(requests, refs, message):
    if not isinstance(requests, list) or not 1 <= len(requests) <= 4:
        raise ValueError('tool requests must contain 1–4 units')
    seen = set()
    validated = []
    for req in requests:
        if not isinstance(req, dict) or set(req) != {'request_id', 'tool_name', 'arguments', 'unresolved_mentions'}:
            raise ValueError('invalid tool request shape')
        name, rid = req['tool_name'], req['request_id']
        if name not in FIELDS or not isinstance(rid, str) or not rid or rid in seen:
            raise ValueError('unknown tool or duplicate request ID')
        seen.add(rid)
        args = req['arguments']
        if not isinstance(args, dict) or set(args) - FIELDS[name]:
            raise ValueError('unknown tool argument')
        for field, ref in args.items():
            if not isinstance(ref, str) or ref not in refs or refs[ref]['field'] != field:
                raise ValueError('input reference or role mismatch')
        if name == 'compare_vehicles' and args.get('vehicle_ids') != 'entities':
            raise ValueError('comparison must retain all known entities')
        unknown = req['unresolved_mentions']
        if not isinstance(unknown, list) or any(not isinstance(x, str) or not x.strip() or
                fold(x) not in fold(message) for x in unknown):
            raise ValueError('ungrounded unresolved mention')
        validated.append(deepcopy(req))
    return validated


def projection(data, vehicle, facts):
    def take(f):
        if f:
            facts.append(f)
            return f.get('number')
    price = take(data.price(vehicle))
    range_value = take(data.range(vehicle))
    speed_fact = data.attribute_fact(vehicle, 'max_speed_kmh')
    speed = value(vehicle.get('performance', {}).get('max_speed_kmh')) if speed_fact else None
    if speed_fact:
        facts.append(speed_fact)
    charge_fact = data.charging(vehicle)
    charge = value(vehicle.get('charging', {}).get('standard_charge_hours')) if charge_fact else None
    if charge_fact:
        facts.append(charge_fact)
    configs = {}
    rows = vehicle.get('ranges', [])
    default = value(vehicle.get('battery_system', {}).get('commercial_default_count'))
    maximum = max((value(r.get('battery_count')) or 0 for r in rows), default=0)
    for label, count in [('included', default), ('maximum', maximum)]:
        f = data.range(vehicle, count)
        configs[label] = {'battery_count': count, 'range_km': take(f),
                          'purchase_price_vnd': price if count == default else None}
    return {'vehicle_id': vehicle['vehicle_id'], 'name': vehicle['name'],
            'effective_purchase_price_vnd': price,
            'performance': {'range_standard_km': range_value, 'max_speed_kmh': speed},
            'charging': {'charging_time_standard_hours': charge}, 'configurations': configs}


def execute(data, req, refs):
    name = req['tool_name']
    args = {k: refs[v]['value'] for k, v in req['arguments'].items()}
    result = {'schema_version': 1, 'request_id': req['request_id'], 'tool_name': name,
              'tool_version': VERSION, 'status': 'ok', 'inputs_used': deepcopy(args),
              'input_provenance': {k: deepcopy(refs[v]) for k, v in req['arguments'].items()},
              'outputs': {}, 'catalog_facts': [], 'source_refs': [], 'assumptions': [],
              'warnings': [], 'missing': [], 'data_fingerprint': data.fingerprint,
              'calculation_scope': 'catalog comparison'}
    if name == 'calculate_operating_cost':
        result['calculation_scope'] = 'Chi phí năng lượng mỗi tháng; chưa gồm thuê/đổi pin hoặc tổng chi phí sở hữu. Xe xăng chỉ là kịch bản tham chiếu, không phải dữ liệu Honda'
    elif name == 'calculate_installment':
        result['calculation_scope'] = 'Mô phỏng niên kim; không phải đề nghị tín dụng'
    facts = result['catalog_facts']
    try:
        if name == 'compare_vehicles':
            ids = args.get('vehicle_ids', [])
            if not ids and not req['unresolved_mentions']:
                result.update(status='needs_info', missing=['Bạn muốn so sánh những mẫu xe nào?'])
                return result
            result['outputs'] = compare_vehicles([data.by_id[i] for i in ids],
                evidence_adapter=lambda v: projection(data, v, facts))
            if len(ids) < 2 or req['unresolved_mentions']:
                result['status'] = 'partial' if facts else 'no_evidence'
                result['missing'] = ['Chưa có dữ liệu so sánh đầy đủ cho: ' +
                    (', '.join(req['unresolved_mentions']) or 'mẫu xe còn thiếu')]
        else:
            missing = sorted(REQUIRED[name] - set(args))
            vehicle = data.by_id.get(args.get('vehicle_id'))
            if not vehicle and not (name == 'calculate_installment' and args.get('vehicle_price_vnd')):
                missing.append('vehicle_id')
            elif name == 'calculate_operating_cost':
                for f in (data.price(vehicle), data.range(vehicle)):
                    if f:
                        facts.append(f)
            if name == 'calculate_installment':
                if 'vehicle_price_vnd' not in args and vehicle:
                    price = data.price(vehicle)
                    if price:
                        args['vehicle_price_vnd'] = price['number']
                        facts.append(price)
                        result['input_provenance']['vehicle_price_vnd'] = {'origin': 'catalog', 'fact': price}
                    else:
                        missing.append('vehicle_price_vnd')
                elif 'vehicle_price_vnd' not in args and not vehicle:
                    missing.append('vehicle_price_vnd')
            profile = None
            if name == 'calculate_operating_cost':
                profile = next((p for p in data.energy_profiles if p['vehicle_id'] == args.get('vehicle_id')
                    and p['configuration_id'] == args.get('configuration_id') and p.get('usable_for_estimate') is True), None)
                if not profile or not profile.get('source_ids') or any(s not in data.sources or
                        data.sources[s].get('source_type') == 'unknown' or
                        not current(data.sources[s].get('effective_from'), data.sources[s].get('effective_to'))
                        for s in profile['source_ids']):
                    missing.append('verified_energy_profile')
            result['inputs_used'] = deepcopy(args)
            if missing:
                result.update(status='needs_info', missing=sorted(set(missing)))
            elif name == 'calculate_installment':
                result['outputs'] = calculate_installment(**{k: v for k, v in args.items() if k != 'vehicle_id'})
            else:
                p = {**profile, 'source_url': ', '.join(profile['source_ids']),
                     'source_vehicle_verified_at': ', '.join(str(data.sources[s].get('captured_at'))
                                                             for s in profile['source_ids'])}
                energy = {'ev_energy_profiles': [p], 'electricity': {'simple_reference_estimate': {},
                    'public_charge': {'source_url': None, 'verified_at': None}},
                    'gasoline': {}, 'assumptions': {}}
                result['outputs'] = calculate_operating_cost(**args, energy_inputs=energy)
                result['source_refs'] = [data.cite(s) for s in profile['source_ids']]
            result['inputs_used'] = deepcopy(args)
            result['assumptions'] = result['outputs'].get('assumptions', [])
            result['warnings'] = result['outputs'].get('warnings', [])
            if profile and result['outputs']:
                result['input_provenance']['energy_profile'] = {'origin': 'derived_data_v4',
                                                               'profile': deepcopy(profile)}
                result['assumptions'] = result['assumptions'] + [{
                    'profile_id': profile['profile_id'], 'battery_count': profile['battery_count'],
                    'assumed_charge_efficiency': profile['assumed_charge_efficiency'],
                    'is_estimate': True, 'source_ids': profile['source_ids']}]
    except (ValueError, KeyError, TypeError, ArithmeticError, RuntimeError, OSError) as exc:
        result.update(status='error', outputs={}, error=type(exc).__name__, reason=str(exc))
    for f in facts:
        for s in f['sources']:
            if s not in result['source_refs']:
                result['source_refs'].append(s)
    return result


def answer_parts(results):
    parts = []
    for r in results:
        for f in r['catalog_facts']:
            if not any(p['text'] == f['text'] for p in parts):
                parts.append({'text': f['text'], 'sources': f['sources']})
        output = r['outputs']
        if r['tool_name'] == 'compare_vehicles':
            units = {'effective_purchase_price_vnd': 'VNĐ', 'range_standard_km': 'km',
                     'max_speed_kmh': 'km/h', 'charging_time_standard_hours': 'giờ'}
            labels = {'effective_purchase_price_vnd': 'giá mua gồm pin', 'range_standard_km': 'tầm công bố cấu hình mặc định',
                      'max_speed_kmh': 'tốc độ tối đa', 'charging_time_standard_hours': 'thời gian sạc tiêu chuẩn'}
            names = {v['vehicle_id']: v['name'] for v in output.get('vehicles', [])}
            for diff in output.get('differences', []):
                a, b = names[diff['from_vehicle_id']], names[diff['to_vehicle_id']]
                for field, n in diff['to_minus_from'].items():
                    if n is not None:
                        parts.append({'text': f'Chênh lệch {b} trừ {a}: {labels[field]} = {n:,} {units[field]}.',
                                      'sources': r['source_refs']})
                for config in diff['range_comparisons']:
                    label = 'mặc định' if config['configuration'] == 'included' else 'tối đa'
                    parts.append({'text': f'Cấu hình {label}: {a} {config["from_battery_count"]} pin, '
                                  f'{config["from_range_km"] if config["from_range_km"] is not None else "chưa có dữ liệu"} km; '
                                  f'{b} {config["to_battery_count"]} pin, '
                                  f'{config["to_range_km"] if config["to_range_km"] is not None else "chưa có dữ liệu"} km. '
                                  + ('Hai cấu hình có số pin khác nhau. ' if not config['same_battery_count'] else '')
                                  + ('Chưa đủ giá tương ứng để so chi phí mua hai cấu hình.' if not config['price_comparable'] else ''),
                                  'sources': r['source_refs']})
        elif output:
            labels = {
                'monthly_distance_km': ('Quãng đường mỗi tháng', 'km'),
                'ev_energy_kwh_per_month': ('Điện năng ước tính mỗi tháng', 'kWh'),
                'electricity_cost_per_month_vnd': ('Tiền điện mỗi tháng', 'VNĐ'),
                'gasoline_liters_per_month': ('Xăng tham chiếu mỗi tháng', 'lít'),
                'gasoline_cost_per_month_vnd': ('Tiền xăng tham chiếu mỗi tháng', 'VNĐ'),
                'estimated_saving_per_month_vnd': ('Chênh lệch xăng trừ điện mỗi tháng', 'VNĐ'),
                'monthly_payment_vnd': ('Khoản góp mô phỏng mỗi tháng', 'VNĐ'),
                'principal_vnd': ('Tiền vay mô phỏng', 'VNĐ'),
                'total_repayment_vnd': ('Tổng trả gồm tiền trả trước', 'VNĐ'),
                'total_interest_vnd': ('Tổng lãi mô phỏng', 'VNĐ'),
            }
            for key, (label, unit) in labels.items():
                if key in output:
                    parts.append({'text': f'{label}: {output[key]:,} {unit}.', 'sources': r['source_refs']})
            if r['tool_name'] == 'calculate_installment':
                parts.append({'text': 'Đây là mô phỏng, chưa xét duyệt, không phải đề nghị tín dụng; cần xác nhận bên cho vay.', 'sources': []})
        for disclosure in r['assumptions'] + r['warnings']:
            parts.append({'text': 'Giả định/giới hạn: ' + (disclosure if isinstance(disclosure, str)
                          else json.dumps(disclosure, ensure_ascii=False)), 'sources': r['source_refs']})
        if r['missing']:
            labels = {'vehicle_id': 'mẫu xe', 'vehicle_price_vnd': 'giá xe',
                      'annual_interest_rate_percent': 'lãi suất năm',
                      'down_payment_vnd': 'tiền trả trước', 'months': 'số tháng góp',
                      'charging_mode': 'hình thức sạc',
                      'configuration_id': 'cấu hình pin', 'daily_distance_km': 'quãng đường/ngày',
                      'days_per_month': 'số ngày sử dụng/tháng',
                      'electricity_price_vnd_per_kwh': 'đơn giá điện',
                      'gasoline_price_vnd_per_liter': 'giá xăng',
                      'gasoline_liters_per_100km': 'mức tiêu hao xe xăng',
                      'gas_consumption_l_per_100km': 'mức tiêu hao xe xăng',
                      'verified_energy_profile': 'hồ sơ năng lượng đã xác minh'}
            parts.append({'text': 'Để tính chính xác hơn, cần: ' +
                          ', '.join(labels.get(item, item) for item in r['missing']) + '.',
                          'sources': []})
        if r['status'] == 'error':
            parts.append({'text': 'Không tính được: ' + r['reason'], 'sources': []})
    return parts
