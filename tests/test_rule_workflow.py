"""REQ-04 deterministic routing, mask planning, and quick-menu coverage."""

import asyncio

import pytest

from app.graph import process
from app.nlu.schema import BudgetKind
from app.nlu.slots import confirm_pending_amount, extract_slots
from app.nlu.workflow import (
    clarification_for_plan,
    detect_quick_menu,
    quick_menu_reply,
    recommendation_plan,
)


@pytest.mark.parametrize(
    ("mask", "search", "asks"),
    [
        (0, False, ("user_type",)),
        (1, False, ("budget",)),
        (2, False, ("user_type",)),
        (3, False, ("daily_km",)),
        (4, False, ("user_type",)),
        (5, False, ("budget",)),
        (6, False, ("user_type",)),
        (7, True, ()),
        (8, False, ("user_type",)),
        (9, False, ("budget",)),
        (10, False, ("user_type",)),
        (11, False, ("daily_km",)),
        (12, False, ("user_type",)),
        (13, False, ("budget",)),
        (14, False, ("user_type",)),
        (15, True, ()),
    ],
)
def test_known_recommendation_intent_has_deterministic_plan_for_every_mask(mask, search, asks):
    budget_kind = BudgetKind.purchase if mask & 2 else None
    plan = recommendation_plan(mask, budget_kind)
    assert plan.execute_search is search
    assert plan.ask_for == asks


def test_per_month_amount_never_becomes_purchase_filter():
    plan_without_distance = recommendation_plan(2, BudgetKind.per_month)
    plan_with_distance = recommendation_plan(6, BudgetKind.per_month)
    assert not plan_without_distance.execute_search
    assert "user_type" in plan_without_distance.ask_for
    assert plan_without_distance.ask_for == ("user_type",)
    assert not plan_with_distance.execute_search
    assert plan_with_distance.ask_for == ("user_type",)


def test_unknown_money_role_blocks_search_and_explains_choices():
    plan = recommendation_plan(0, None, amount_role_unconfirmed=True)
    assert not plan.execute_search
    assert "khoản khác" in clarification_for_plan(plan)


@pytest.mark.parametrize(
    ("utterance", "action"),
    [
        ("Xe bán chạy", "best_selling"),
        ("Thanh toán, đặt cọc, trả góp", "payment"),
        ("Thuê pin, đổi pin", "battery"),
        ("So sánh xe điện và xe xăng", "gasoline_compare"),
        ("Showroom gần nhất", "showroom"),
    ],
)
def test_documented_quick_menu_labels_are_recognized(utterance, action):
    assert detect_quick_menu(utterance) == action
    assert quick_menu_reply(action)


def test_pending_unknown_amount_can_be_resolved_by_explicit_confirmation():
    pending = extract_slots("Mình có 8 triệu")
    resolved = confirm_pending_amount(pending, "Đó là ngân sách mua xe")
    assert resolved is not None
    assert resolved.budget_million == 8
    assert resolved.budget_kind is BudgetKind.purchase


def test_rule_and_quick_menu_do_not_call_any_model(monkeypatch):
    import app.graph as graph

    def forbidden(*args, **kwargs):
        raise AssertionError("rule/menu path called a model")

    monkeypatch.setattr(graph, "phrase", forbidden)
    rule_result, _ = asyncio.run(process("req04-rule", "Tôi muốn mua xe, ngân sách 15 triệu"))
    menu_result, _ = asyncio.run(process("req04-menu", "Showroom gần nhất"))
    assert rule_result["path"] == "rule"
    assert menu_result["path"] == "rule"
    assert menu_result["used_tools"] == []
    assert "tỉnh hoặc thành phố" in menu_result["reply"]


def test_unknown_intent_uses_explicit_jev_ask_path_without_legacy_classifier(monkeypatch):
    import app.graph as graph
    from app.nlu.classifier import FakeIntentClassifier

    fake = FakeIntentClassifier()
    monkeypatch.setattr(graph, "CLASSIFIER", fake)
    result, _ = asyncio.run(process("req04-unknown", "Mình đang phân vân"))
    assert result["path"] == "jev_ask"
    assert result["intent"] == "unclear"
    assert len(fake.calls) == 1


def test_unrelated_vague_turn_does_not_replay_recommendation_from_stored_slots(monkeypatch):
    import app.graph as graph
    from app.nlu.classifier import FakeIntentClassifier

    fake = FakeIntentClassifier()
    monkeypatch.setattr(graph, "CLASSIFIER", fake)
    state = None
    for message in (
        "Tôi là sinh viên",
        "25km một ngày, đi học",
        "30 củ",
    ):
        _, state = asyncio.run(process("req04-context-switch", message, state))

    result, _ = asyncio.run(
        process("req04-context-switch", "Ba mẹ cho tôi ít tiền, nhà xa lắm.", state)
    )

    assert result["path"] == "jev_ask"
    assert result["intent"] == "unclear"
    assert result["mask"] == 7
    assert result["used_tools"] == []
    assert fake.calls


def test_returning_to_advice_asks_whether_to_reuse_or_start_fresh(monkeypatch):
    import app.graph as graph
    from app.nlu.classifier import FakeIntentClassifier

    fake = FakeIntentClassifier()
    monkeypatch.setattr(graph, "CLASSIFIER", fake)
    monkeypatch.setattr(graph, "phrase", lambda *_args, **_kwargs: (None, {"input_tokens": 0, "output_tokens": 0}))
    state = None
    for message in (
        "Tôi là sinh viên",
        "25km một ngày",
        "30 triệu",
    ):
        _, state = asyncio.run(process("req04-reentry", message, state))
    old_recommendation = state["slots"]["_last_recommendation_reply"]
    _, state = asyncio.run(process("req04-reentry", "Ba mẹ cho tôi ít tiền, nhà xa lắm.", state))

    choice, state = asyncio.run(process("req04-reentry", "Tư vấn chọn xe", state))
    assert choice["path"] == "rule"
    assert choice["used_tools"] == []
    assert "xem thêm các mẫu xe khác" in choice["reply"]
    assert "đặt lại nhu cầu" in choice["reply"]
    assert state["pending_clarification"]["intent"] == "recommendation_reentry"

    shown, shown_state = asyncio.run(process("req04-reentry", "Xem lại gợi ý cũ", state))
    assert shown["reply"] == old_recommendation
    assert shown["used_tools"] == []
    assert shown_state["pending_clarification"] is None

    continued, continued_state = asyncio.run(process("req04-reentry", "Tiếp tục nhu cầu cũ", state))
    assert "search_vehicles" in continued["used_tools"]
    assert continued_state["pending_clarification"] is None

    # Reproduce the reported sequence: choose the old suggestion first, then
    # ask for a new need after the one-turn choice prompt has ended.
    _, shown_state = asyncio.run(process("req04-reentry", "Gợi ý cũ", state))
    fresh, fresh_state = asyncio.run(
        process("req04-reentry", "Tôi muốn được tư vấn nhu cầu mới", shown_state)
    )
    assert fresh["used_tools"] == []
    assert "Xe dành cho ai" in fresh["reply"]
    assert "bao nhiêu km" not in fresh["reply"]
    assert fresh_state["slots"].get("budget_million") is None
    assert fresh_state["slots"].get("daily_km") is None

    new_audience_budget, fresh_state = asyncio.run(
        process("req04-reentry", "shipper, 45 triệu", fresh_state)
    )
    assert new_audience_budget["path"] == "rule"
    assert new_audience_budget["used_tools"] == []
    assert "Khoản tiền" in new_audience_budget["reply"]
    assert fresh_state["slots"]["user_type"] == "SHIPPER"
    assert fresh_state["slots"]["budget_million"] is None
    assert fresh_state["slots"]["daily_km"] is None

    confirmed_budget, fresh_state = asyncio.run(
        process("req04-reentry", "45 triệu là ngân sách mua xe", fresh_state)
    )
    assert "search_vehicles" in confirmed_budget["used_tools"]
    assert "tạm giả định" in confirmed_budget["reply"]
    assert fresh_state["slots"]["budget_million"] == 45
    assert fresh_state["slots"]["daily_km"] is None


def test_new_recommendation_context_accepts_shipper_and_budget_with_classifier(monkeypatch):
    import app.graph as graph
    from app.nlu.classifier import FakeIntentClassifier

    fake = FakeIntentClassifier()
    monkeypatch.setattr(graph, "CLASSIFIER", fake)
    monkeypatch.setattr(graph, "phrase", lambda *_args, **_kwargs: (None, {"input_tokens": 0, "output_tokens": 0}))
    _, fresh_state = asyncio.run(
        process("req04-fresh-slots", "Tư vấn nhu cầu mới", None)
    )

    result, new_state = asyncio.run(
        process("req04-fresh-slots", "shipper, 45 triệu", fresh_state)
    )

    assert result["used_tools"] == []
    assert result["path"] == "rule"
    assert new_state["slots"]["user_type"] == "SHIPPER"
    assert new_state["slots"]["budget_million"] is None
    assert new_state["slots"]["daily_km"] is None
    assert fake.calls
    assert "Khoản tiền" in result["reply"]

    completed, completed_state = asyncio.run(
        process("req04-fresh-slots", "100 km mỗi ngày", new_state)
    )
    assert "search_vehicles" in completed["used_tools"]
    assert completed_state["slots"]["daily_km"] == 100
    assert "tạm giả định" in completed["reply"]
    assert fake.calls


def test_unclear_jev_uses_configured_gpt_intent_fallback(monkeypatch):
    import app.graph as graph
    from app.nlu.schema import Intent, IntentResult, ResultSource

    class UnclearJev:
        source = ResultSource.jev

        def classify(self, text, context=None):
            from app.nlu.classifier import ClassifierProviderError
            raise ClassifierProviderError("simulated provider failure")

    usage = {"input_tokens": 120, "output_tokens": 20}
    fallback_result = IntentResult(
        intent=Intent.recommend_vehicle,
        confidence=0.9,
        reason="test fallback",
        source=ResultSource.llm,
    )
    monkeypatch.setattr(graph, "CLASSIFIER", UnclearJev())
    monkeypatch.setattr(graph, "_llm_intent_fallback", lambda _text, _state: (fallback_result, usage))

    result, _ = asyncio.run(process("req04-llm-fallback", "Mình đang phân vân"))

    assert result["intent"] == "recommend_vehicle"
    assert result["path"] == "llm"
    assert result["model_calls"] == 2
    assert result["used_tools"] == []


def test_complaint_takes_priority_over_buy_keyword_and_is_forwarded_to_jev_path(monkeypatch):
    import app.graph as graph
    from app.nlu.classifier import FakeIntentClassifier

    fake = FakeIntentClassifier()
    monkeypatch.setattr(graph, "CLASSIFIER", fake)
    result, _ = asyncio.run(
        process("req04-complaint", "Tôi muốn mua xe Evo nhưng xe của mình hết pin nhanh")
    )
    assert result["path"] == "jev_ask"
    assert result["intent"] == "unclear"
    assert result["used_tools"] == []
    assert "phản ánh" in result["reply"]
    assert fake.calls


def test_unknown_money_is_not_passed_to_catalog_filter():
    result, _ = asyncio.run(process("req04-money", "Tôi muốn mua xe, tôi có 8 triệu"))
    assert result["mask"] & 2 == 0
    assert result["used_tools"] == []
    assert "Khoản tiền" in result["reply"]

