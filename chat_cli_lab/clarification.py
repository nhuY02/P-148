"""Bounded clarification state kept only in the current chat process."""
from __future__ import annotations

import re
import time
from data_source import fold
from session_turns import session_kind

TTL_SECONDS = 600
MAX_ATTEMPTS = 2
CONFIRMED = ("vehicles", "budget_vnd", "monthly_income_vnd", "down_payment_vnd",
             "monthly_payment_limit_vnd", "term_months", "daily_km", "charge_type", "price_type")


def make_pending(message: str, slots: dict, question: str, attempts: int = 0) -> dict:
    q = fold(question)
    missing = []
    if re.search(r"[-−–]\s*\d.*km/h", message):
        missing.append("speed_operator")
    if re.search(r"mau xe|xe nao", q):
        missing.append("vehicle")
    if re.search(r"ngan sach|muc tien", q):
        missing.append("budget_role" if slots.get('budget_vnd') is not None and
                       'khoan nao khac' in q else "budget")
    if re.search(r"tra thang|tra gop|cach mua", q):
        missing.append("payment_method")
    if "tra truoc" in q:
        missing.append("down_payment")
    if "gop toi da" in q or "moi thang" in q:
        missing.append("monthly_payment_limit")
    if "bao nhieu thang" in q or "ky han" in q:
        missing.append("term_months")
    return {"raw_message": message, "confirmed_conditions": {
        key: slots[key] for key in CONFIRMED
        if slots.get(key) not in (None, [], "unspecified")},
        "clarification_question": question, "missing": missing,
        "created_at": time.monotonic(), "attempts": attempts}


def resume(pending: dict, reply: str, slots: dict) -> tuple[str | None, str]:
    """Return a revalidated input or an explicit reason for not merging."""
    if time.monotonic() - pending["created_at"] >= TTL_SECONDS:
        return None, "expired"
    q = fold(reply).strip()
    if re.fullmatch(r"(?:huy|bo qua|doi chu de|thoi|khong can)[.! ]*", q):
        return None, "cancelled"
    if session_kind(slots):
        return None, 'new_session_turn'
    if re.search(r"\btra thang\b", q) and "tra gop" in fold(pending["raw_message"]):
        return None, "new_question"
    missing = pending["missing"]
    if 'budget_role' in missing and re.fullmatch(
            r'(?:toi da|ngan sach(?: mua xe)?(?: toi da)?|han muc)[.!\s]*', q):
        amount = pending['confirmed_conditions'].get('budget_vnd')
        if type(amount) is int and amount > 0:
            return f'Ngân sách mua xe tối đa {amount} đồng', 'confirmed_budget_role'
    if 'budget_role' in missing and slots.get('budget_vnd') is not None and not slots.get('explicit_vehicles'):
        if re.fullmatch(r'(?:ngan sach(?: mua xe)?(?: toi da)?\s+)?\d+(?:[.,]\d+)?\s*'
                        r'(?:trieu|tr|vnd|dong)(?:\s+thi sao)?[?.!\s]*', q):
            # Replace the unconfirmed amount; do not concatenate two conflicting
            # amounts or silently confirm its financial role.
            return reply, 'replaced_pending_amount'
    if "speed_operator" in missing:
        correction = re.fullmatch(r"(duoi|khong qua|toi da|bang)\s+(\d+(?:[.,]\d+)?)\s*(?:km/h)?[.! ]*", q)
        if correction:
            # Explicit user correction replaces the ambiguous signed value;
            # retaining the old sign would correctly fail the planner guard.
            original = pending["raw_message"]
            corrected = re.sub(r"[-−–]\s*\d+(?:[.,]\d+)?\s*km/h", reply.strip().rstrip(".! ") +
                               ("" if "km/h" in q else " km/h"), original, count=1)
            if not re.search(r"toc do", fold(corrected)):
                corrected = "Tốc độ tối đa " + corrected
            return corrected, "corrected_speed"
    new_question = bool(re.search(
        r"\?|bao nhieu|mat bao lau|\b(?:gia|sac)\b|thoi tiet|"
        r"\b(?:cac|nhung)\s+(?:loai|mau|phien ban)|liet ke|danh sach|"
        r"so sanh|thong tin|goi y|xe nao phu hop|muon mua|chon xe", q))
    relevant = bool(
        ("vehicle" in missing and slots.get("explicit_vehicles") and not new_question)
        or ("budget" in missing and slots.get("budget_vnd") is not None and not new_question)
        or ("payment_method" in missing and re.search(r"tra thang|tra gop", q)))
    for key, slot, label in (("down_payment", "down_payment_vnd", "Trả trước "),
                             ("monthly_payment_limit", "monthly_payment_limit_vnd", "Góp tối đa ")):
        if key in missing and (slots.get(slot) is not None or re.fullmatch(
                r"\d+(?:[.,]\d+)?\s*(?:trieu|tr|vnd|dong)(?:/thang)?", q)):
            relevant = True
            if slots.get(slot) is None:
                reply = label + reply
    if "term_months" in missing and (slots.get("term_months") is not None or re.fullmatch(r"\d+\s*thang", q)):
        relevant = True
        if slots.get("term_months") is None:
            reply = "Kỳ hạn " + reply
    if relevant:
        if "budget" in missing and slots.get("budget_vnd") is not None and not re.search(
                r"ngan sach|han muc|toi da|duoi", q):
            reply = "Ngân sách mua xe tối đa: " + reply
        merged = pending["raw_message"] + "; " + reply
        return (merged, "merged") if len(merged) <= 1000 else (None, "too_long")
    if new_question or slots.get("explicit_vehicles") or any(slots.get(k) is not None for k in
            ('monthly_income_vnd', 'down_payment_vnd', 'monthly_payment_limit_vnd')):
        return None, "new_question"
    return None, "unrelated_reply"
