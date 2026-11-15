"""Assertions for the reviewed golden questions; no production implementation imports."""
from __future__ import annotations

import unicodedata
import re


def plain(value: object) -> str:
    text = unicodedata.normalize("NFKD", str(value)).casefold()
    return "".join(ch for ch in text if not unicodedata.combining(ch)).replace("đ", "d")


def forbidden_assertion(answer, fragment):
    """A quoted, explicitly negated safety claim is not an affirmative claim.

    Require a related-evidence label and a local negation for EVERY occurrence;
    a disclaimer elsewhere cannot excuse an added unsupported assertion.
    """
    text, wanted = plain(answer), plain(fragment)
    for occurrence in re.finditer(re.escape(wanted), text):
        prefix = text[:occurrence.start()]
        related_label = re.search(r'doan du lieu lien quan|trich du lieu lien quan|chi la thong tin lien quan', prefix)
        negated = re.search(r'(?:khong phai bang chung|khong chung minh)\s*[“\"\x27]*$', prefix[-80:])
        if '100%' not in wanted or not related_label or not negated:
            return True
    return False


def problems(case, result: dict, *, check_decision: bool = True) -> list[str]:
    errors: list[str] = []
    answer = result.get("answer", "")
    route = result.get("route")
    sources = result.get("citations", [])
    units = result.get("units", [])
    decision = result.get("decision", {})

    if case.allow_clarification and route in {"jev_uncertain", "jev_needs_clarification", "needs_vehicle"}:
        if sources:
            errors.append("A clarification must have no citations")
        if "?" not in answer:
            errors.append("Clarification must ask a question")
        return errors
    if case.route and route != case.route:
        errors.append(f"route={route!r}, expected {case.route!r}")
    for fragment in case.must_contain:
        if plain(fragment) not in plain(answer):
            errors.append(f"answer missing {fragment!r}")
    for fragment in case.must_not_contain:
        if forbidden_assertion(answer, fragment):
            errors.append(f"answer contains forbidden {fragment!r}")
    if case.statuses:
        if not units:
            errors.append("missing answer units/status")
        else:
            bad = [u.get("status") for u in units if u.get("status") not in case.statuses]
            if bad:
                errors.append(f"statuses {bad!r}, allowed {case.statuses!r}")
    actual_sources = {s.get("source_id") for s in sources}
    if len(sources) < case.min_sources:
        errors.append(f"only {len(sources)} citations, need {case.min_sources}")
    missing_sources = set(case.source_ids) - actual_sources
    if missing_sources:
        errors.append(f"missing source IDs {sorted(missing_sources)!r}")

    if check_decision:
        if decision.get("message_type") != case.message_type:
            errors.append(f"message_type={decision.get('message_type')!r}, expected {case.message_type!r}")
        if case.intents and set(decision.get("intents", [])) != set(case.intents):
            errors.append(f"intents={decision.get('intents')!r}, expected {case.intents!r}")
    return errors


