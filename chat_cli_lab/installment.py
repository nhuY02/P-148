"""Verified financing boundary. Promotions are never treated as loan terms."""
from datetime import date
from data_source import current, value

FIELDS = ("formula", "annual_rate_percent", "fees_vnd", "fees_complete",
          "term_months", "minimum_down_payment_vnd")


def verified_terms(data, vehicle_id, location=None, today=None):
    today = today or date.today()
    candidates, rejected = [], []
    for policy in data.policies:
        if policy.get("policy_type") != "installment_loan":
            continue
        scope = policy.get("applicability") or {}
        if not isinstance(scope, dict) or type(scope.get("vehicle_ids")) is not list:
            rejected.append("phạm vi áp dụng chưa rõ")
            continue
        if vehicle_id not in scope["vehicle_ids"]:
            continue
        if scope.get("price_type") != "purchase_with_battery" or scope.get("location") != (location or "national"):
            rejected.append("phạm vi giá/vùng")
            continue
        try:
            active = (bool(policy.get("effective_from")) and bool(policy.get("effective_to")) and
                      current(policy["effective_from"], policy["effective_to"], today))
        except (ValueError, TypeError):
            active = False
        if not active:
            rejected.append("ngày hiệu lực")
            continue
        facts, terms, missing = [], {}, []
        for field in FIELDS:
            raw = policy.get(field)
            fact = data.fact(f"Điều khoản {field}: {value(raw)}", raw, vehicle_id,
                             f"installment:{policy.get('policy_id')}:{field}")
            if not fact:
                missing.append(field)
            else:
                facts.append(fact)
                terms[field] = value(raw)
        if missing:
            rejected.extend(missing)
            continue
        if (terms["formula"] != "zero_interest_equal_principal" or
                type(terms["annual_rate_percent"]) not in (int, float) or terms["annual_rate_percent"] != 0 or
                type(terms["fees_vnd"]) is not int or terms["fees_vnd"] != 0 or
                terms["fees_complete"] is not True or
                type(terms["term_months"]) is not list or not terms["term_months"] or
                any(type(n) is not int or n <= 0 for n in terms["term_months"]) or
                type(terms["minimum_down_payment_vnd"]) is not int or terms["minimum_down_payment_vnd"] < 0):
            rejected.append("công thức/lãi/phí/kỳ hạn chưa được hỗ trợ hoặc chưa đủ")
            continue
        candidates.append((terms, facts))
    if len(candidates) == 1:
        return candidates[0], []
    if len(candidates) > 1:
        return None, ["nhiều bộ điều khoản cùng áp dụng, chưa xác định hợp đồng nào"]
    return None, sorted(set(rejected)) or ["công thức, lãi suất, phí đầy đủ, kỳ hạn, hiệu lực và phạm vi áp dụng"]


def advise(data, vehicle_id, profile, location=None):
    missing_user = []
    if not vehicle_id:
        missing_user.append("Bạn đang xem mẫu xe nào?")
    for key, question in (("down_payment_vnd", "Bạn dự kiến trả trước bao nhiêu?"),
                          ("monthly_payment_limit_vnd", "Bạn muốn góp tối đa bao nhiêu mỗi tháng?"),
                          ("term_months", "Bạn muốn góp trong bao nhiêu tháng?")):
        if type(profile.get(key)) is not int or profile[key] <= 0:
            missing_user.append(question)
    verified, absent = verified_terms(data, vehicle_id, location)
    if not verified:
        text = "Chưa tính chính xác tiền góp được: Data v4 thiếu điều khoản đã xác minh về " + ", ".join(absent) + "."
        if missing_user:
            text += " " + missing_user[0]
        return [{"text": text, "sources": []}], "needs_info" if missing_user else "no_evidence"
    if missing_user:
        return [{"text": missing_user[0], "sources": []}], "needs_info"
    terms, facts = verified
    price = data.price(data.by_id[vehicle_id], "purchase_with_battery", location)
    if not price or type(price["number"]) is not int or price["number"] <= 0:
        return [{"text": "Thiếu giá mua gồm pin đã xác minh để tính khoản vay.", "sources": []}], "no_evidence"
    down, months = profile["down_payment_vnd"], profile["term_months"]
    if down < terms["minimum_down_payment_vnd"] or down >= price["number"] or months not in terms["term_months"]:
        return [{"text": "Tiền trả trước hoặc kỳ hạn không khớp điều khoản đã xác minh; bạn kiểm tra lại nhé?",
                 "sources": []}], "needs_info"
    principal = price["number"] - down
    quotient, remainder = divmod(principal, months)
    maximum = quotient + bool(remainder)
    sources = {s["source_id"]: s for f in [price, *facts] for s in f["sources"]}
    label = "trong" if maximum <= profile["monthly_payment_limit_vnd"] else "vượt"
    text = (f"Theo điều khoản không lãi và không phí đã xác minh: phần gốc còn lại {principal:,.0f} VNĐ; "
            f"góp tối đa {maximum:,.0f} VNĐ/tháng trong {months} tháng, {label} mức góp bạn nêu. "
            f"Có {remainder} kỳ trả {maximum:,.0f} VNĐ và {months-remainder} kỳ trả {quotient:,.0f} VNĐ. "
            "Đây là phép tính theo điều khoản, chưa xác nhận được duyệt vay.")
    return [{"text": text, "sources": list(sources.values())}], "grounded"
