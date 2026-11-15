"""Bind a vehicle referent for elliptical turns; never filter source retrieval."""
import re
from data_source import fold
from parse import parse_message


def property_fragment(slots):
    q = slots['normalized_message'].strip(' .?!,')
    if slots.get('location'):
        q = re.sub(r'\b(?:o|tai)\s+' + re.escape(fold(slots['location'])) + r'\b', '', q).strip()
    q = re.sub(r'^(?:cho (?:toi|minh|em) (?:hoi|biet)|(?:toi|minh|em) hoi)\s+', '', q)
    # Bare property questions have no new subject. A self-contained question
    # such as "giá cổ phiếu" does not match this grammar.
    return bool(re.fullmatch(r'(?:(?:the con|vay con|the|vay|con)\s+)?(?:gia(?:\s+(?:xe|mua|lan banh|gom pin))?|bao gia|'
                    r'bao nhieu(?: tien)?)(?:\s+(?:bao nhieu|la bao nhieu|the nao|thi sao|voi|nhe))?', q))


def vehicle_followup(slots):
    q = slots['normalized_message']
    if re.search(r'\b(?:xe nay|mau nay|xe do|mau do|con nay|hai xe tren|cac xe tren)\b', q) or re.match(r'^no\b', q):
        return True
    if property_fragment(slots):
        return True
    return bool(slots.get('attribute') or slots.get('feature') or slots.get('policy_topic')
        or slots.get('daily_km') is not None or slots.get('battery_count') is not None
        or slots.get('charge_type') != 'unspecified'
        or re.match(r'^(?:sac (?:bao lau|mat|o|tai)|pin (?:gi|bao|duoc)|'
                    r'(?:di|chay) duoc|di toi dau|tam hoat dong|toc do|tra gop|tra truoc)\b', q))


def resolve_vehicle_turn(message, data, previous=(), unresolved_previous=False):
    raw = parse_message(message, data)
    known = list(raw['explicit_vehicles'])
    q = raw['normalized_message']
    refers_back = bool(re.search(r'\b(?:xe nay|mau nay|hai xe tren|cac xe tren|trong so do)\b', q))
    catalog = not refers_back and bool(re.search(
        r'\b(?:xe nao|mau nao|cac (?:mau )?xe|tat ca (?:cac )?(?:mau )?xe|'
        r'nhung (?:loai |mau )?xe|danh muc xe)\b', q))
    unknown_switch = not known and bool(re.search(
        r'\b(?:doi sang|chuyen sang|muon mua xe)\s+(?!dien\b|moi\b|re\b)[a-z]', q))
    # A leading discourse phrase (e.g. "thế còn giá") is not an unknown model.
    unresolved = (raw['unresolved_vehicle'] and (bool(known) or not property_fragment(raw))) or unknown_switch
    if known:
        ids, origin = known, 'explicit'
    elif catalog:
        ids, origin, unresolved = [], 'catalog', False
    elif unresolved:
        ids, origin = [], 'unresolved'
    elif vehicle_followup(raw) and previous and not unresolved_previous:
        ids, origin = list(previous), 'session'
    else:
        ids, origin = [], 'none'
        if vehicle_followup(raw) and unresolved_previous:
            origin, unresolved = 'unresolved', True
    resolved = (f"{' và '.join(data.by_id[i]['name'] for i in ids)}: {message}"
                if origin == 'session' else message)
    slots = parse_message(message, data, ids)
    if origin == 'session':
        slots['vehicles'] = list(ids)
        slots['vehicle_id'] = ids[0] if len(ids) == 1 else None
        slots['unresolved_vehicle'] = False
        slots['explicit_vehicles'] = list(ids)
        slots['explicit_vehicle_id'] = ids[0] if len(ids) == 1 else None
        slots['known_entities'] = list(ids)
    slots['raw_explicit_vehicles'] = known
    slots['vehicle_scope_origin'] = origin
    slots['resolved_question'] = resolved
    context = {'raw_question': message, 'resolved_question': resolved,
               'vehicle_ids': ids, 'origin': origin, 'unresolved': bool(unresolved)}
    return slots, context
