"""Purchase ceiling policy; income and installment amounts are never ceilings."""
import re


def ceiling_conditions(message, slots):
    from planner import verified_conditions
    return [{"field": field, "operator": op, "value": amount, "unit": unit, "raw_span": span}
            for field, op, amount, unit, span in verified_conditions(message, slots)
            if field == "purchase_budget"]


def purchase_ceiling(slots, conditions):
    if slots.get("price_context") == "installment":
        return None, "<=", "Bạn muốn trả góp; cần kiểm điều khoản ở phần 11."
    if slots.get("price_context") not in (None, "catalog_purchase"):
        return None, "<=", "Bạn muốn dùng ngân sách cho giá catalog gồm pin hay giá theo điều kiện khác?"
    if slots.get("price_type") == "vehicle_without_battery":
        return None, "<=", "Bộ lọc dùng giá mua gồm pin; bạn muốn dùng ngân sách cho cấu hình này không?"
    money = [c for c in conditions if c["field"] == "purchase_budget"]
    if len({(c["value"], c["operator"]) for c in money}) > 1:
        return None, "<=", "Bạn muốn dùng ngân sách tối đa nào cho lần gợi ý này?"
    amount = money[0]["value"] if money else slots.get("budget_vnd")
    op = money[0]["operator"] if money else "<="
    if amount is not None:
        explicit = bool(re.search(r"\b(?:ngan sach|han muc)\b|\b(?:toi da|duoi)\s+\d+(?:[.,]\d+)?\s*(?:trieu|tr\b|vnd|dong)",
                                  slots["normalized_message"]))
        followup = bool(slots.get("session_budget_vnd") and re.search(
            r"\b(?:neu len|tang len)\b", slots["normalized_message"]))
        if not explicit and not followup:
            return None, op, "Số tiền này là ngân sách mua xe tối đa hay khoản nào khác?"
    else:
        amount = slots.get("session_budget_vnd")
        op = slots.get("session_budget_operator", "<=")
    if type(amount) is not int or amount <= 0 or op not in {"<", "<="}:
        return None, op, "Bạn cho biết ngân sách mua xe tối đa lớn hơn 0 nhé?"
    return amount, op, None
