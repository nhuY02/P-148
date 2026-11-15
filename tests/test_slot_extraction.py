"""REQ-03 deterministic Vietnamese slot extraction tests."""

import pytest

from app.nlu.normalize import normalize
from app.nlu.rules import route
from app.nlu.schema import AmountRole, BudgetKind, ExtractedSlots, Need, UserType
from app.nlu.slots import (
    compute_mask,
    detect_complaint,
    extract_slots,
    merge_slots,
    needs_amount_clarification,
)


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("  Tôi là SINH VIÊN  ", "toi la sinh vien"),
        ("Shipper giao hàng", "shipper giao hang"),
        ("Đặt cọc và thuê pin", "dat coc va thue pin"),
    ],
)
def test_normalization_keeps_exact_original_and_matches_accentless_text(text, expected):
    result = normalize(text)
    assert result["original"] == text
    assert result["plain"] == expected


@pytest.mark.parametrize(
    ("text", "amount", "role"),
    [
        ("Mình có 8,5 triệu", 8.5, AmountRole.unknown),
        ("Ba mẹ cho tui 8 triệu rưỡi", 8.5, AmountRole.unknown),
        ("Ngân sách mua xe tầm 15.000.000", 15.0, AmountRole.purchase),
        ("Ngân sách dự kiến 15,000,000 đồng", 15.0, AmountRole.purchase),
        ("Tôi có ngân sách 8.000.000 VND", 8.0, AmountRole.purchase),
        ("Tôi dành 8tr mỗi tháng để trả góp", 8.0, AmountRole.per_month),
        ("Tôi đặt cọc 8 củ", 8.0, AmountRole.deposit),
        ("Có 8 triệu một tháng", 8.0, AmountRole.unknown),
    ],
)
def test_money_values_are_candidates_and_only_explicit_roles_are_assigned(text, amount, role):
    slots = extract_slots(text)
    assert slots.amount_candidate_million == amount
    assert slots.amount_role is role
    if role is AmountRole.purchase:
        assert slots.budget_million == amount
        assert slots.budget_kind is BudgetKind.purchase
    elif role is AmountRole.per_month:
        assert slots.budget_million == amount
        assert slots.budget_kind is BudgetKind.per_month
    elif role is AmountRole.deposit:
        assert slots.deposit_amount_million == amount
        assert slots.budget_million is None
    else:
        assert slots.budget_million is None
        assert slots.deposit_amount_million is None


def test_amount_and_distance_are_extracted_independently_for_multiple_numbers():
    slots = extract_slots("Ngân sách mua xe 15.000.000, mỗi ngày đi 25 cây")
    assert slots.budget_million == 15
    assert slots.daily_km == 25
    assert len(slots.amount_candidates) == 1

    assert extract_slots("Xe chạy 25km mỗi ngày, đi xa lắm").daily_km == 25
    assert extract_slots("Nhà xa lắm").daily_km is None
    assert extract_slots("Mình có 15 và đi 25km").amount_candidates == []

    mixed = extract_slots("Ngân sách mua xe 15 triệu, đặt cọc 5 triệu")
    assert mixed.budget_million == 15
    assert mixed.deposit_amount_million == 5
    assert [candidate.role for candidate in mixed.amount_candidates] == [
        AmountRole.purchase,
        AmountRole.deposit,
    ]


def test_basic_subject_needs_and_complaint_signal_are_separate_from_intent():
    slots = extract_slots("Mình là sinh viên, tư vấn mua xe và so sánh xe xăng")
    assert slots.user_type is UserType.HSSV
    assert slots.needs == [Need.SO_SANH_XE_DIEN_XANG, Need.MUAXE]

    complaint = "Tôi muốn mua xe nhưng xe hiện tại hết pin nhanh, không như cam kết"
    assert detect_complaint(complaint)
    assert Need.MUAXE in extract_slots(complaint).needs
    assert not detect_complaint("Tôi muốn mua xe điện mới")


def test_unknown_money_does_not_set_budget_deposit_or_mask_and_requests_clarification():
    extracted = extract_slots("Ba mẹ cho tôi 8 triệu, nhà xa lắm")
    assert extracted.amount_candidate_million == 8
    assert extracted.amount_role is AmountRole.unknown
    assert extracted.budget_million is None
    assert extracted.deposit_amount_million is None
    assert compute_mask(extracted) == 0
    assert needs_amount_clarification(extracted)


def test_mask_covers_all_sixteen_confirmed_slot_combinations():
    for expected in range(16):
        slots = ExtractedSlots(
            user_type=UserType.HSSV if expected & 1 else None,
            budget_million=10 if expected & 2 else None,
            budget_kind=BudgetKind.purchase if expected & 2 else None,
            daily_km=20 if expected & 4 else None,
            needs=[Need.MUAXE] if expected & 8 else [],
        )
        assert compute_mask(slots) == expected

    # A number without a confirmed role or a deposit alone does not set bit 2.
    assert compute_mask(ExtractedSlots(amount_candidate_million=8, amount_role=AmountRole.unknown)) == 0
    assert compute_mask(ExtractedSlots(deposit_amount_million=8)) == 0
    assert compute_mask({"budget_million": 15, "budget_kind": "purchase", "_last_intent": "recommend_vehicle"}) == 2
    monthly = extract_slots("Ngân sách 8 triệu mỗi tháng để trả góp")
    assert monthly.budget_kind is BudgetKind.per_month
    assert compute_mask(monthly) == 10  # budget bit + TRAGOP need bit


def test_merge_retains_prior_confirmed_slots_and_does_not_promote_new_unknown_amount():
    previous = ExtractedSlots(
        user_type=UserType.SHIPPER,
        budget_million=15,
        budget_kind=BudgetKind.purchase,
        daily_km=40,
        needs=[Need.MUAXE],
    )
    current = extract_slots("Ba mẹ cho tôi 8 triệu")
    merged = merge_slots(previous, current)
    assert merged.user_type is UserType.SHIPPER
    assert merged.budget_million == 15
    assert merged.budget_kind is BudgetKind.purchase
    assert merged.amount_candidate_million == 8
    assert merged.amount_role is AmountRole.unknown
    assert compute_mask(merged) == 15
    assert needs_amount_clarification(merged)


def test_user_type_and_need_phrases_match_with_and_without_accents():
    plain = extract_slots("toi di lam va can doi pin, bao hanh")
    accented = extract_slots("Tôi đi làm và cần đổi pin, bảo hành")
    assert plain.user_type is accented.user_type is UserType.NGUOI_DI_LAM
    assert plain.needs == accented.needs == [Need.DOIPIN]


def test_legacy_rule_budget_slot_never_receives_unknown_or_monthly_amounts():
    unknown = route("Tư vấn mua xe, ba mẹ cho tôi 8 triệu")
    monthly = route("Tư vấn mua xe, ngân sách của tôi 8 triệu một tháng")
    assert unknown is not None and unknown.slots.budget_million is None
    assert monthly is not None and monthly.slots.budget_million is None
