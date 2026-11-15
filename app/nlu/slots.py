"""Deterministic Vietnamese slot extraction and mask calculation."""

from __future__ import annotations

import re
from typing import Any

from app.nlu.normalize import normalize
from app.nlu.schema import (
    AmountCandidate,
    AmountRole,
    BudgetKind,
    ExtractedSlots,
    Need,
    UserType,
)

_NUMBER = re.compile(r"(?<!\d)\d+(?:[.,]\d+)*(?!\d)")
_WORD = re.compile(r"\s*([a-z]+)")
_KM_UNITS = {"km", "cay", "kilomet", "kilometer", "kilometers", "kilometre", "kilometres"}
_MONEY_UNITS = {"trieu", "tr", "m", "cu"}
_CURRENCY_UNITS = {"vnd", "dong", "d"}
_COMPLAINT_PHRASES = (
    "khong nhu cam ket",
    "het pin nhanh",
    "loi",
    "hong",
    "sac khong vao",
    "bao hanh mai chua",
    "that vong",
)


def _has_phrase(text: str, phrase: str) -> bool:
    return re.search(r"(?<!\w)" + re.escape(phrase) + r"(?!\w)", text) is not None


def _parse_number(token: str, has_unit: bool) -> float:
    separators = sum(token.count(mark) for mark in ".,")
    if separators > 1:
        return float(token.replace(".", "").replace(",", ""))
    if separators == 1:
        mark = "." if "." in token else ","
        left, right = token.split(mark)
        # A single 3-digit group without an explicit unit is a thousands separator.
        if len(right) == 3 and not has_unit:
            return float(left + right)
        return float(left + "." + right)
    return float(token)


def _number_spans(text: str) -> list[dict[str, Any]]:
    spans: list[dict[str, Any]] = []
    for match in _NUMBER.finditer(text):
        unit_match = _WORD.match(text, match.end())
        unit = unit_match.group(1) if unit_match else ""
        end = unit_match.end() if unit_match else match.end()
        if unit in _MONEY_UNITS:
            ruoi_match = re.match(r"\s+ruoi\b", text[end:])
            if ruoi_match:
                end += ruoi_match.end()
        if not unit and text[match.end():match.end() + 1].isspace():
            ruoi_match = re.match(r"\s+ruoi\b", text[match.end():])
            if ruoi_match:
                end = match.end() + ruoi_match.end()
        spans.append(
            {
                "start": match.start(),
                "end": end,
                "token": match.group(),
                "unit": unit,
                "raw": text[match.start():end],
                "value": _parse_number(match.group(), bool(unit)),
            }
        )
    return spans


def _amount_role(
    text: str, span: dict[str, Any], all_spans: list[dict[str, Any]]
) -> tuple[AmountRole, BudgetKind | None]:
    center = (span["start"] + span["end"]) / 2

    def marker_is_about_this_amount(marker: str, max_distance: int = 55) -> bool:
        matches = re.finditer(r"(?<!\w)" + re.escape(marker) + r"(?!\w)", text)
        for marker_match in matches:
            marker_center = (marker_match.start() + marker_match.end()) / 2
            distances = [
                abs(marker_center - (item["start"] + item["end"]) / 2)
                for item in all_spans
            ]
            if (
                distances
                and distances.index(min(distances)) == all_spans.index(span)
                and abs(marker_center - center) <= max_distance
            ):
                return True
        return False

    deposit = any(
        marker_is_about_this_amount(marker)
        for marker in ("dat coc", "tien coc", "coc truoc", "deposit")
    )
    if deposit:
        return AmountRole.deposit, None

    monthly_marker = any(
        marker_is_about_this_amount(marker)
        for marker in ("moi thang", "mot thang", "1 thang", "hang thang", "/thang", "/ thang", "per month")
    )
    installment_marker = any(
        marker_is_about_this_amount(marker) for marker in ("tra gop", "installment")
    )
    budget_marker = (
        marker_is_about_this_amount("ngan sach")
        or marker_is_about_this_amount("budget")
        or marker_is_about_this_amount("tam gia")
        or marker_is_about_this_amount("khoang gia")
        or marker_is_about_this_amount("muc gia")
        or (marker_is_about_this_amount("gia") and not monthly_marker)
    )
    if monthly_marker and (installment_marker or budget_marker):
        return AmountRole.per_month, BudgetKind.per_month

    # A stated budget or price range is an intended vehicle budget unless the user explicitly
    # makes it monthly (handled above). Mere possession/receipt of money is not.
    if budget_marker:
        return AmountRole.purchase, BudgetKind.purchase

    spend_marker = any(
        marker_is_about_this_amount(marker)
        for marker in ("bo ra", "danh cho", "co the chi", "co the bo", "tam", "khoang", "du tinh", "dinh chi")
    )
    explicit_spend = (spend_marker and marker_is_about_this_amount("mua xe")) or (
        any(marker_is_about_this_amount(w) for w in ("xe", "con xe", "chiec xe", "xe tam")) and not monthly_marker
    )
    if explicit_spend:
        return AmountRole.purchase, BudgetKind.purchase
    # With multiple values, do not attach an unstated role to the wrong amount.
    return AmountRole.unknown, None


def extract_slots(text: str) -> ExtractedSlots:
    """Extract explicit slots; unknown money remains a candidate, never a budget."""
    normalized = normalize(text)
    plain = normalized["plain"]

    preference_aliases = {
        "feminine": ("nu tinh", "thanh lich", "dieu dang"),
        "lightweight": ("nhe", "trong luong nhe"),
        "easy_to_handle": ("de dat", "de xoay so", "de dieu khien"),
        "low_seat": ("yen thap", "de chong chan"),
    }
    preferences = [
        tag for tag, aliases in preference_aliases.items()
        if any(_has_phrase(plain, alias) for alias in aliases)
    ]

    user_type = None
    if any(_has_phrase(plain, phrase) for phrase in ("hoc sinh", "sinh vien", "hssv", "di hoc", "den truong")):
        user_type = UserType.HSSV
    elif any(_has_phrase(plain, phrase) for phrase in ("shipper", "giao hang", "xe om", "cho hang", "van chuyen hang")):
        user_type = UserType.SHIPPER
    elif any(_has_phrase(plain, phrase) for phrase in ("di lam", "cong so", "dan van phong", "van phong", "nguoi di lam")):
        user_type = UserType.NGUOI_DI_LAM

    needs: list[Need] = []
    need_phrases = (
        (Need.TRAGOP, ("tra gop", "gop hang thang")),
        (Need.DATCOC, ("dat coc",)),
        (Need.THUEPIN, ("thue pin",)),
        (Need.DOIPIN, ("doi pin",)),
        (Need.SO_SANH_XE_DIEN_XANG, ("so sanh",)),
        (Need.XE_BAN_CHAY, ("ban chay",)),
        (Need.MUAXE, ("mua xe", "de xuat", "tu van")),
    )
    for need, phrases in need_phrases:
        if any(_has_phrase(plain, phrase) for phrase in phrases):
            needs.append(need)

    spans = _number_spans(plain)
    daily_km = next(
        (
            span["value"]
            for span in spans
            if span["unit"] in _KM_UNITS
        ),
        None,
    )
    candidates: list[AmountCandidate] = []
    for span in spans:
        unit = span["unit"]
        if unit in _KM_UNITS:
            continue
        if unit in _MONEY_UNITS:
            value_million = span["value"]
            if re.search(r"\bruoi\b", span["raw"]):
                value_million += 0.5
        elif unit in _CURRENCY_UNITS:
            value_million = span["value"] / 1_000_000
        elif span["value"] >= 100_000:
            value_million = span["value"] / 1_000_000
        else:
            continue
        role, kind = _amount_role(plain, span, spans)
        candidates.append(
            AmountCandidate(value_million=value_million, raw_text=span["raw"], role=role, budget_kind=kind)
        )

    budget_candidates = [candidate for candidate in candidates if candidate.role == AmountRole.purchase]
    monthly_candidates = [candidate for candidate in candidates if candidate.role == AmountRole.per_month]
    deposit_candidates = [candidate for candidate in candidates if candidate.role == AmountRole.deposit]
    # If the utterance gives multiple values for one semantic slot, keep them as
    # candidates and ask for clarification instead of picking one arbitrarily.
    confirmed_budget_candidates = [*budget_candidates, *monthly_candidates]
    budget = confirmed_budget_candidates[0].value_million if len(confirmed_budget_candidates) == 1 else None
    budget_kind = (
        BudgetKind.purchase
        if len(confirmed_budget_candidates) == 1 and budget_candidates
        else BudgetKind.per_month
        if len(confirmed_budget_candidates) == 1 and monthly_candidates
        else None
    )
    deposit = deposit_candidates[0].value_million if len(deposit_candidates) == 1 else None

    primary = candidates[0] if len(candidates) == 1 else None
    role = primary.role if primary else AmountRole.unknown

    color = None
    try:
        from app.tools.catalog import get_catalog_color_names
        cat_colors = get_catalog_color_names()
        # Sort by length descending so longer/more specific colors match first (e.g. "trang ngoc trai" before "trang")
        for c_cand in sorted(cat_colors, key=lambda x: len(normalize(x)["plain"]), reverse=True):
            cand_plain = normalize(c_cand)["plain"]
            # For short/single-word common colors (e.g. "do", "den", "vang", "trang"), require a color prefix
            # like "mau", "xe", "tong" or require the color to be multi-word (e.g. "do tuoi", "den nham", "trang ngoc trai")
            # to avoid false positives like "tu do" matching "do" or "dien" matching "den".
            is_single_word = " " not in cand_plain.strip()
            if is_single_word:
                pattern = r"(?<!\w)(?:mau|xe|tong|son)\s+" + re.escape(cand_plain) + r"(?!\w)"
            else:
                pattern = r"(?<!\w)" + re.escape(cand_plain) + r"(?!\w)"
            if re.search(pattern, plain):
                color = c_cand
                break
    except Exception:
        pass

    models: list[str] = []
    try:
        from app.tools.catalog import catalog
        catalog_models = sorted([r["name"] for r in catalog() if r.get("status") == "active"], key=lambda m: len(normalize(m)["plain"]), reverse=True)
        for m in catalog_models:
            m_plain = normalize(m)["plain"]
            if re.search(r"(?<!\w)" + re.escape(m_plain) + r"(?!\w)", plain):
                if m not in models:
                    models.append(m)
    except Exception:
        pass
    model = models[0] if models else None

    return ExtractedSlots(
        user_type=user_type,
        amount_candidate_million=primary.value_million if primary else None,
        amount_candidates=candidates,
        amount_role=role,
        budget_million=budget,
        budget_kind=budget_kind,
        deposit_amount_million=deposit,
        daily_km=daily_km,
        color=color,
        preferences=preferences,
        needs=needs,
        models=models,
        model=model,
    )


def detect_complaint(text: str) -> bool:
    """Detect documented complaint signals independent of recommendation keywords."""
    plain = normalize(text)["plain"]
    water_context = any(_has_phrase(plain, phrase) for phrase in ("loi nuoc", "di loi nuoc", "ngap nuoc"))
    signals = [phrase for phrase in _COMPLAINT_PHRASES if phrase != "loi"]
    return any(_has_phrase(plain, phrase) for phrase in signals) or (
        not water_context and _has_phrase(plain, "loi")
    )


def merge_slots(previous: ExtractedSlots | dict[str, Any] | None, current: ExtractedSlots) -> ExtractedSlots:
    """Merge explicit updates; unknown money does not overwrite confirmed slots."""
    previous_values = previous.model_dump() if isinstance(previous, ExtractedSlots) else previous or {}
    allowed_fields = set(ExtractedSlots.model_fields)
    merged = ExtractedSlots.model_validate(
        {key: value for key, value in previous_values.items() if key in allowed_fields}
    ).model_dump()
    update = current.model_dump(exclude_none=True)
    for key, value in update.items():
        if key in {"amount_candidates", "needs", "models", "preferences"}:
            if value:
                merged[key] = value if key == "amount_candidates" else list(dict.fromkeys([*merged.get(key, []), *value]))
        elif key == "amount_candidate_million":
            if value is not None:
                merged[key] = value
        elif key == "amount_role":
            if current.amount_candidates:
                merged[key] = value
        elif value is not None:
            merged[key] = value
    return ExtractedSlots.model_validate(merged)


def confirm_pending_amount(
    previous: ExtractedSlots | dict[str, Any] | None, confirmation_text: str
) -> ExtractedSlots | None:
    """Apply an explicit user confirmation to one previously unknown amount."""
    previous_values = previous.model_dump() if isinstance(previous, ExtractedSlots) else previous or {}
    allowed_fields = set(ExtractedSlots.model_fields)
    state = ExtractedSlots.model_validate(
        {key: value for key, value in previous_values.items() if key in allowed_fields}
    )
    unknown = [candidate for candidate in state.amount_candidates if candidate.role == AmountRole.unknown]
    if len(unknown) != 1:
        return None

    plain = normalize(confirmation_text)["plain"]
    if any(_has_phrase(plain, phrase) for phrase in ("dat coc", "tien coc", "khoan coc")):
        role, kind = AmountRole.deposit, None
    elif (
        any(_has_phrase(plain, phrase) for phrase in ("tra gop", "tien gop"))
        and any(_has_phrase(plain, phrase) for phrase in ("moi thang", "hang thang", "mot thang", "1 thang"))
    ):
        role, kind = AmountRole.per_month, BudgetKind.per_month
    elif any(
        _has_phrase(plain, phrase)
        for phrase in ("ngan sach mua xe", "tien mua xe", "dung de mua xe", "chi de mua xe", "mua xe", "mua", "ngan sach")
    ):
        role, kind = AmountRole.purchase, BudgetKind.purchase
    else:
        return None

    selected = unknown[0]
    resolved = selected.model_copy(update={"role": role, "budget_kind": kind})
    values = state.model_dump()
    values["amount_candidates"] = [
        resolved if candidate is selected else candidate for candidate in state.amount_candidates
    ]
    values["amount_candidate_million"] = selected.value_million
    values["amount_role"] = role
    if role in (AmountRole.purchase, AmountRole.per_month):
        values["budget_million"] = selected.value_million
        values["budget_kind"] = kind
    else:
        values["deposit_amount_million"] = selected.value_million
    return ExtractedSlots.model_validate(values)


def compute_mask(slots: ExtractedSlots | dict[str, Any]) -> int:
    """Return only bits backed by confirmed, merged slots; never infer intent."""
    if isinstance(slots, ExtractedSlots):
        normalized = slots
    else:
        allowed_fields = set(ExtractedSlots.model_fields)
        normalized = ExtractedSlots.model_validate(
            {key: value for key, value in slots.items() if key in allowed_fields}
        )
    mask = 0
    if normalized.user_type is not None:
        mask |= 1
    if normalized.budget_million is not None and normalized.budget_kind is not None:
        mask |= 2
    if normalized.daily_km is not None:
        mask |= 4
    if normalized.needs:
        mask |= 8
    return mask


def needs_amount_clarification(slots: ExtractedSlots | dict[str, Any]) -> bool:
    normalized = ExtractedSlots.model_validate(slots)
    return (
        normalized.amount_role == AmountRole.unknown
        and (
            normalized.amount_candidate_million is not None
            or any(candidate.role == AmountRole.unknown for candidate in normalized.amount_candidates)
        )
    )
