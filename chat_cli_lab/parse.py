"""Normalize Vietnamese text and extract verifiable answer-changing slots.

Live intent classification belongs to Jev or the AI interpretation fallback.
"""
from __future__ import annotations

from difflib import SequenceMatcher
import re
import unicodedata

from data_source import fold
from settings import number


ABBREVIATIONS = {"bn": "bao nhieu", "ko": "khong", "k": "khong",
                 "hok": "khong", "hs": "hoc sinh", "e": "em",
                 "hn": "ha noi", "hcm": "ho chi minh", "tphcm": "ho chi minh",
                 "sg": "sai gon"}
DOMAIN_TERMS = {"sac", "nhanh", "phanh", "gia", "pin", "chong", "chay",
                "bao", "hanh", "quang", "duong", "nhieu", "hoc", "sinh",
                "shipper"}
# Common words whose edit distance to a domain term is small. Preserve them
# so "danh sách" / "ngân sách" cannot become a charging question.
NO_FUZZY = {"sach", "dong", "giua"}  # Common words must not become domain fields.
LOCATIONS = {"ha noi": "Hà Nội", "ho chi minh": "TP. Hồ Chí Minh",
             "sai gon": "TP. Hồ Chí Minh"}
NUMBER_WORDS = {"mot": 1, "hai": 2, "ba": 3, "bon": 4}


def normalized(text: str) -> str:
    raw = fold(text)

    def replace(match):
        token = match.group()
        if token in ABBREVIATIONS:
            return ABBREVIATIONS[token]
        if len(token) < 4 or token in DOMAIN_TERMS or token in NO_FUZZY:
            return token
        matches = sorted(((SequenceMatcher(None, token, word).ratio(), word)
                          for word in DOMAIN_TERMS if word[0] == token[0]), reverse=True)
        if matches and matches[0][0] >= number("P148_FUZZY_MIN_SIMILARITY", 0.8, 0.5, 1.0) and (
                len(matches) == 1 or matches[0][0] - matches[1][0] >= number("P148_FUZZY_MIN_GAP", 0.08, 0.0, 0.5)):
            return matches[0][1]
        return token

    return re.sub(r"[a-z0-9]+", replace, raw)


def budget_vnd(text: str) -> int | None:
    # Currency is read before accent folding: đống (a pile) is not đồng.
    clean = unicodedata.normalize('NFC', text).lower()
    match = re.search(r"(\d+(?:[.,]\d+)?)\s*(?:triệu|trieu|tr)\b", clean)
    if match:
        return int(float(match.group(1).replace(",", ".")) * 1_000_000)
    match = re.search(r"\b(\d{1,3}(?:[.,]\d{3})+|\d+)\s*(?:vnd|đồng|dong)\b", clean)
    if match:
        if re.search(r'\b(?:đồng|dong)$', match.group()) and re.match(
                r'\s+(?:xe|đồ|do|người|nguoi)\b', clean[match.end():]):
            return None
        return int(re.sub(r"[.,]", "", match.group(1)))
    match = re.search(r"\b(\d{1,3}(?:[.,]\d{3}){2,})\s*(?:vnd|d|dong)?\b", clean)
    if match:
        return int(re.sub(r"[.,]", "", match.group(1)))
    return None


def amount_after(text: str, role_pattern: str) -> int | None:
    """Read an amount in the same clause as an explicit money role."""
    original = unicodedata.normalize('NFC', text)
    match = re.search(r"\b(?:" + role_pattern +
                      r")\b[^,.;!?]{0,30}?(\d+(?:[.,]\d+)?\s*"
                      r"(?:trieu|tr\b|vnd\b|dong\b))", fold(original))
    return budget_vnd(original[match.start(1):match.end(1)]) if match else None


def daily_km(text: str) -> float | None:
    clean = normalized(text)
    distance_unit = r"(?:km|cay)"
    if not re.search(r"\d+(?:[.,]\d+)?\s*" + distance_unit + r"\b", clean):
        return None
    # Only near a distance, tolerate one mistyped character in the day marker.
    # This leaves the general query normalizer's stricter threshold intact.
    def day_word(match):
        word = match.group()
        return ("ngay" if len(word) == 4 and word[0] == "n" and word[-1] == "y"
                and SequenceMatcher(None, word, "ngay").ratio() >= 0.75 else word)

    clean = re.sub(r"\b[a-z]+\b", day_word, clean)
    match = re.search(r"(\d+(?:[.,]\d+)?)\s*" + distance_unit + r"\s*(?:/|moi\s*)?ngay", clean)
    if not match:
        match = re.search(r"(?:moi\s+)?ngay\b[^.?!]{0,25}?(\d+(?:[.,]\d+)?)\s*" + distance_unit + r"\b", clean)
    return float(match.group(1).replace(",", ".")) if match else None


def has_private_data(text: str) -> bool:
    return bool(re.search(
        r"(?<!\w)(?:\+84|0)(?:[\s().-]*\d){9,10}(?!\d)|\b\S+@\S+\.\S+\b", text))


def _location(q: str) -> str | None:
    match = re.search(r"\b(?:o|tai|khu vuc)\s+([a-z][a-z\s]{1,35})", q)
    if not match:
        for alias, display in LOCATIONS.items():
            if re.search(r"\b" + re.escape(alias) + r"\b", q):
                return display
        return None
    phrase = re.split(r"\b(?:gia|bao nhieu|la|co|khong|thi|the|nhu|duoc|mua)\b",
                      match.group(1), maxsplit=1)[0].strip()
    if not phrase:
        return None
    for alias, display in LOCATIONS.items():
        if phrase == alias or phrase.startswith(alias + " "):
            return display
    # Keep other named locations as a distinct condition; do not assume catalog
    # prices are local prices for an unfamiliar place.
    return phrase.title() if len(phrase.split()) <= 4 else None


def unresolved_vehicle(q: str, explicit: list[str]) -> bool:
    """Do not reuse a previous vehicle when the user names a new unknown model."""
    comparison = bool(re.search(r"\bso sanh\b|\bxe nao\s+(?:re|dat)\s+hon\b", q))
    if comparison and re.search(r"\bva\b", q) and len(explicit) < 2:
        return True
    if explicit:
        return False
    if re.search(r"\b(?:xe|con)\s+nay\b|\bno\b", q):
        return False
    # A model-like noun phrase before a factual predicate is an explicit entity,
    # even when it is absent from this catalog.
    match = re.match(r"\s*(?:xe\s+)?(.{2,45}?)\s+(?:gia|sac|di\s+duoc|chay\s+duoc|bao\s+hanh|thue\s+pin|co\s+ho\s+tro)\b", q)
    if not match:
        return False
    candidate = match.group(1).strip()
    return candidate not in {"gia xe", "xe", "xe nay", "con nay", "con", "toi", "em", "minh",
                             "doi sang", "chuyen sang", "neu", "neu doi sang", "neu chuyen sang"}


ATTRIBUTE_PATTERNS = {
    "range_km": r"tam hoat dong|quang duong|di duoc bao xa|chay duoc bao xa",
    "max_speed_kmh": r"(?:toc do|van toc) (?:toi da|cuc dai)|chay nhanh nhat",
    "max_motor_power_w": r"cong suat toi da|cong suat dong co",
    "seat_height_mm": r"chieu cao yen|yen cao bao nhieu|yen xe nao|yen thap",
    "storage_liters": r"dung tich cop|cop xe bao nhieu|cop bao nhieu|cop lon|cop rong|cop to|cop nhieu|cop\s+\d+(?:[.,]\d+)?\s*(?:lit|l)\b",
    "payload_kg": r"tai trong|cho duoc bao nhieu kg|cho\s+\d+(?:[.,]\d+)?\s*kg|cho hang|giao hang|shipper",
    "vehicle_weight_kg": r"trong luong xe|xe nang bao nhieu",
    "chemistry": r"loai pin|dong pin|cac dong pin|cong nghe pin|pin gi|pin lfp|hoa hoc pin",
    "colors": r"\bmau\b|mau sac",
    "license_requirement": r"bang lai|giay phep lai xe|can bang",
    "battery_installation": r"thao pin|pin thao|rut pin|pin co dinh",
    "battery_swap_supported": r"doi pin|tram doi pin",
}
FEATURE_PATTERNS = {
    "usb_charging": r"\busb\b|cong sac dien thoai",
    "reverse": r"so lui|chay lui|\breverse\b",
    "auto_hold": r"auto\s*hold|giu phanh tu dong",
    "side_stand_sensor": r"cam bien chan chong",
    "pedals": r"ban dap",
    "ABS": r"\babs\b|(?:phanh\s+)?chong\s+bo\s+cung(?:\s+phanh)?",
}

def parse_message(message: str, data, current_vehicle: str | list[str] | None = None) -> dict:
    q = normalized(message)
    explicit_vehicles = data.vehicles_in(message)
    previous = ([current_vehicle] if isinstance(current_vehicle, str) else
                list(current_vehicle or []))
    unresolved = unresolved_vehicle(q, explicit_vehicles)
    vehicles = [] if unresolved else (explicit_vehicles or previous)
    vehicle_id = vehicles[0] if len(vehicles) == 1 else None
    student = bool(re.search(r"\b(?:toi|em|minh|ban)\s+(?:la\s+)?hoc\s+sinh\b", q))
    university_student = bool(re.search(
        r"\b(?:toi|em|minh|ban)\s+(?:la\s+)?sinh\s+vien\b", q))
    delivery_rider = bool(re.search(r"\b(?:shipper|giao\s+hang)\b", q))
    age_match = re.search(r"\b(\d{1,3})\s*tuoi\b", q)
    age_years = int(age_match.group(1)) if age_match and 1 <= int(age_match.group(1)) <= 120 else None
    too_expensive = bool(re.search(r"qua dat|dat qua|khong phu hop", q))
    negated_feature = bool(re.search(r"\b(?:khong|chua)\s+co\s+(?:tinh nang\s+)?(?:abs|phanh|trang bi)", q))
    feature = next((name for name, pattern in FEATURE_PATTERNS.items()
                    if re.search(pattern, q)), None)
    model_word_without_color = bool(re.search(r'\bmẫu\b', message.lower()) and
                                    not re.search(r'\bmàu\b', message.lower()))
    attribute = next((name for name, pattern in ATTRIBUTE_PATTERNS.items()
                      if re.search(pattern, q) and not (name == 'colors' and
                                                          model_word_without_color)), None)
    without_battery = bool(re.search(r"khong\s+(?:kem|gom|bao gom)\s+pin|chua\s+(?:(?:co|gom|bao gom)\s+)?pin|xe\s+khong\s+pin|\bkhong\s+pin\b", q))
    inclusion_question = bool(re.search(r"co\s+(?:kem|gom|bao gom)\s+pin\s+khong", q))
    compare_price_options = bool(re.search(
        r'kem pin hay|gom pin hay|da co pin|co pin chua|co pin khong', q))
    with_battery = bool(re.search(r"(?:co|kem|gom|bao gom)\s+pin", q)) and not inclusion_question
    price_type = ("vehicle_without_battery" if without_battery else
                  "purchase_with_battery" if with_battery else "unspecified")
    battery_match = re.search(r"\b(\d+|mot|hai|ba|bon)\s*(?:cuc\s+)?pin\b", q)
    compare_battery_options = len(re.findall(
        r'\b(?:\d+|mot|hai|ba|bon)\s*(?:cuc\s+)?pin\b', q)) > 1
    battery_text = battery_match.group(1) if battery_match else None
    battery_count = (int(battery_text) if battery_text and battery_text.isdigit() else
                     NUMBER_WORDS.get(battery_text))
    charge_type = ("fast" if re.search(r"\bsac\s+nhanh\b|\bfast\s*charg", q) else
                   "standard" if re.search(r"\bsac\s+(?:tieu\s+chuan|thuong|binh\s+thuong)\b", q)
                   else "unspecified")
    charge_method = ("DC" if re.search(r"\bdc\b", q) else
                     "AC" if re.search(r"\bac\b", q) else None)
    if charge_method == "DC" and re.search(r"\bsac\b|nap dien", q):
        charge_type = "fast"
    duration = re.search(r"\b(?:duoi|khong qua|toi da)\s+(\d+(?:[.,]\d+)?)\s*gio\b", q)
    duration_limit_hours = float(duration.group(1).replace(",", ".")) if duration else None
    location = _location(q)
    policy_topic = ("warranty" if re.search(r"bao hanh", q) else
                    "rental" if re.search(r"thue pin", q) else
                    "swap_fee" if re.search(r"phi.*doi pin|doi pin.*bao nhieu", q) else
                    "swap_support" if re.search(r"doi pin|tram doi", q) else
                    "maintenance" if re.search(r"bao duong", q) else None)
    price_context = ("on_road" if re.search(r"lan banh|ra bien|phi dang ky", q) else
                     "installment" if re.search(r"tra gop|tra truoc|lai suat", q) else
                     "promotion" if re.search(r"khuyen mai|uu dai|giam gia", q) else
                     "catalog_purchase")
    mentioned_amount = budget_vnd(message)
    monthly_income = amount_after(message, r"luong|thu nhap")
    down_payment = amount_after(message, r"tra truoc")
    monthly_payment_limit = amount_after(message, r"gop toi da|muc gop|tra moi thang|gop moi thang")
    term = re.search(r"\b(?:ky han|thoi han|gop trong|trong)\s+(\d+)\s*thang\b", q)
    term_months = int(term.group(1)) if term else None
    explicit_budget = amount_after(message, r"ngan sach|han muc")
    other_money_role = any(value is not None for value in
                           (monthly_income, down_payment, monthly_payment_limit))
    is_budget = bool(explicit_budget is not None or (
        not other_money_role and re.search(
            r"\bmuc\s+\d|duoi\s+\d|toi da\s+\d|tam\s+\d|vua\s+ngan sach", q)))
    if (mentioned_amount is not None and not other_money_role and not explicit_vehicles
            and not re.search(r"\bgia\b|bao nhieu tien", q)):
        is_budget = True
    quoted_amount = (mentioned_amount if mentioned_amount is not None and
                     not is_budget and (inclusion_question or re.search(r"\bgia\s+\d", q)) else None)
    budget = (explicit_budget if explicit_budget is not None else
              mentioned_amount if is_budget else None)
    commute_km = daily_km(message)
    round_trip = re.search(r'(\d+(?:[.,]\d+)?)\s*km\b[^.?!]{0,25}\b(?:ca di ve|khu hoi|hai chieu)\b', q)
    if not round_trip:
        round_trip = re.search(r'\b(?:ca di ve|khu hoi|hai chieu)\b[^.?!]{0,25}?(\d+(?:[.,]\d+)?)\s*km\b', q)
    trip_km = float(round_trip.group(1).replace(',', '.')) if round_trip else None
    payload_matches = re.findall(r"\b(\d+(?:[.,]\d+)?)\s*kg\b", q)
    payload_requirement_kg = (sum(float(n.replace(',', '.')) for n in payload_matches)
                              if payload_matches and re.search(r'cho|hang|shipper|giao', q)
                              else None)
    payload_is_total = bool(payload_requirement_kg is not None and
                            len(payload_matches) >= 2 and
                            re.search(r'\bnguoi\b', q) and re.search(r'\bhang\b', q))
    signed_amount_ambiguous = bool(re.search(
        r"(?<![\w])[-−–]\s*\d+(?:[.,]\d+)?\s*(?:trieu|tr\b|vnd|dong|km/h)\b", q))

    return {"normalized_message": q,
            "safety_topic": bool(re.search(r'chong chay|chay no|an toan|qua nhiet', q)),
            "vehicles": vehicles, "explicit_vehicles": explicit_vehicles,
            "vehicle_id": vehicle_id,
            "explicit_vehicle_id": explicit_vehicles[0] if len(explicit_vehicles) == 1 else None,
            "known_entities": list(explicit_vehicles),
            "ambiguous_vehicle": len(vehicles) > 1 and not explicit_vehicles,
            "unresolved_vehicle": unresolved,
            "student": student, "university_student": university_student,
            "delivery_rider": delivery_rider,
            "age_years": age_years,
            "user_profile": ({"student": True} if student else
                             {"university_student": True} if university_student else {}),
            "too_expensive": too_expensive, "budget_vnd": budget,
            "monthly_income_vnd": monthly_income,
            "down_payment_vnd": down_payment,
            "monthly_payment_limit_vnd": monthly_payment_limit,
            "term_months": term_months,
            "daily_km": commute_km,
            "trip_km": trip_km,
            "payload_requirement_kg": payload_requirement_kg,
            "payload_is_total": payload_is_total,
            "signed_amount_ambiguous": signed_amount_ambiguous,
            "negated_feature": negated_feature, "feature": feature,
            "attribute": attribute, "price_context": price_context,
            "policy_topic": policy_topic,
            "price_type": price_type, "quoted_amount_vnd": quoted_amount,
            "ask_battery_inclusion": inclusion_question,
            "compare_price_options": compare_price_options,
            "battery_count": battery_count, "location": location,
            "compare_battery_options": compare_battery_options,
            "charge_type": charge_type, "charge_method": charge_method,
            "duration_limit_hours": duration_limit_hours}









