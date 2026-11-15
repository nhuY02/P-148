"""Deterministic intent labels for the API-free CLI mode only.

Live mode uses FAQDecision + validated planner frames/tool requests.
"""
from __future__ import annotations

import re


def classify_offline(slots: dict) -> dict:
    q = slots["normalized_message"]
    purchase = bool(re.search(r"muon mua(?:\s+xe)?|mua xe nay|mua con nay|chot xe|dat coc", q))
    greeting = bool(re.fullmatch(r"\s*(xin chao|chao|hello|hi)[!?.\s]*", q))
    feedback = slots["too_expensive"]
    flags = {
        "price": bool(re.search(r"\bgia\b|bao nhieu tien|\bre hon\b|\bdat hon\b|\b\d+(?:[.,]\d+)?\s*(?:trieu|tr\b).*\bpin\b", q))
                 or bool(slots["budget_vnd"] is not None and slots["vehicle_id"]),
        "range": bool(re.search(r"tam hoat dong|quang duong|bao xa|di duoc.*km|chay duoc.*km", q)),
        "charging": bool(re.search(r"\bsac\b|nap dien|fast\s*charg", q)),
        "safety": bool(re.search(r"chong chay|chay no|an toan|qua nhiet", q)),
        "feature": bool(slots["feature"] or re.search(r"tinh nang|trang bi|\bphanh\b", q)),
        "spec": bool(slots["attribute"]),
        "comparison": False,
        "variants": False,
        "policy": bool(re.search(r"bao hanh|thue pin|doi pin|chinh sach|bao duong", q)),
        "recommendation": bool(re.search(r"nen mua|goi y|tu van|phu hop|chon xe|muon mua xe|gioi thieu.{0,30}\bxe\b", q)),
    }
    if re.search(r"\bxe nao\b", q) and not (flags["feature"] or flags["safety"] or flags["price"]):
        flags["recommendation"] = True
    if flags["recommendation"] and not re.search(r"\bgia\b|bao nhieu tien|\bre hon\b|\bdat hon\b", q):
        flags["price"] = False
    if purchase and not re.search(r"mua xe nay|mua con nay|chot xe|dat coc", q):
        flags["recommendation"] = True
    general_information = bool(re.search(r"\bthong\s+tin\b|\bgioi\s+thieu\b", q))
    if general_information and slots["explicit_vehicles"]:
        flags["recommendation"] = False
    if general_information and (slots["explicit_vehicles"] or not flags["recommendation"]):
        if not any(flags[name] for name in (
                "price", "range", "charging", "safety", "feature", "spec", "policy")):
            flags["overview"] = True
    if (len(slots["explicit_vehicles"]) == 2
            and re.search(r"\b(?:khac(?:\s+nhau)?|so\s+sanh)\b", q)
            and not any(flags[name] for name in (
                "price", "range", "charging", "safety", "feature", "spec", "policy"))):
        flags["comparison"] = True
        flags["recommendation"] = False
    if (len(slots["explicit_vehicles"]) == 1
            and re.search(r"\b(?:cac|nhung)\s+(?:loai|mau|phien\s+ban)(?:\s+xe)?\b|\bdong\s+xe\b", q)
            and not any(flags[name] for name in (
                "price", "range", "charging", "safety", "feature", "spec", "policy"))):
        flags["variants"] = True
        flags["overview"] = False
        flags["recommendation"] = False
    intents = [name for name, on in flags.items() if on]
    profile_update = (slots["student"] or slots["university_student"]
                      or slots["delivery_rider"]
                      or slots["age_years"] is not None or slots["budget_vnd"] is not None
                      or slots["monthly_income_vnd"] is not None
                      or slots["daily_km"] is not None)
    kind = ("feedback" if feedback else
            "profile" if profile_update and not intents and not purchase else
            "purchase" if purchase else "greeting" if greeting else "question")
    return {"message_type": kind, "confidence": 1.0, "intents": intents,
            "multi_intent": len(intents) > 1, "needs_clarification": False,
            "faq_candidate": None, "usage": {}, "source": "offline_rules"}
