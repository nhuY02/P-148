"""Resolve bounded follow-ups from confirmed session state, never catalog edits."""
import re


def explanation_followup(slots, last_outcome):
    q = slots['normalized_message']
    return bool(last_outcome and re.search(r'^(?:sao|tai sao|vi sao|giai thich)\b', q)
                and re.search(r'\b(?:nay|vua|truoc|danh sach|ket qua)\b', q))


def budget_followup(slots, session):
    q = slots['normalized_message'].strip()
    # These explicit follow-ups already have a verified ceiling path. Preserve
    # their original spans for the planner instead of rewriting them.
    if re.search(r'\b(?:neu len|tang len)\b', q):
        return None
    if not session.get('recommendation_active') or not session['profile'].get('budget_vnd'):
        return None
    if (slots.get('explicit_vehicles') or slots.get('signed_amount_ambiguous')
            or slots.get('price_context') != 'catalog_purchase'
            or any(slots.get(k) is not None for k in
                   ('monthly_income_vnd', 'down_payment_vnd', 'monthly_payment_limit_vnd'))):
        return None
    # A short monetary reply can replace a confirmed shopping ceiling. Questions
    # about price, salary, fees, etc. do not satisfy this grammar.
    if not re.fullmatch(
            r'(?:(?:neu|vay|the|doi|tang|giam|len|xuong|con|khoang|tam|duoi|toi da)\s+)*'
            r'\d+(?:[.,]\d+)?\s*(?:trieu|tr|vnd|dong)'
            r'(?:\s+(?:thi sao|duoc khong|nhe|nha))?[?.!\s]*', q):
        return None
    amount = slots.get('budget_vnd')
    if type(amount) is not int or amount <= 0:
        return None
    operator = '<' if re.search(r'\bduoi\b', q) else '<='
    return {'amount': amount, 'operator': operator,
            'effective_message': f"Ngân sách mua xe {'dưới' if operator == '<' else 'tối đa'} {amount} đồng"}


def next_step_request(slots, last_outcome):
    return bool(last_outcome and last_outcome.get('operation') == 'recommend'
                and last_outcome.get('statuses') == ['no_evidence']
                and re.fullmatch(
                    r'(?:(?:vay|the|gio|bay gio|toi|minh|em|thi)\s+)*'
                    r'(?:phai lam sao|lam sao|nen lam gi|co cach nao khac|con lua chon nao)'
                    r'[?.!\s]*', slots['normalized_message'].strip()))
