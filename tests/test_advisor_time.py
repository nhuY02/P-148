"""Clock dates, source dates and price validity must stay distinct."""
import copy
import json
from datetime import UTC, datetime

import pytest

from app.agent.tool_calling import temporal
from app.agent.tool_calling.context import build_messages
from app.agent.tool_calling.scope import scope_messages
from app.agent.tool_calling.vehicle_facts import lookup, render, price_period
from app.nlu.schema import ConversationState
from app.tools import catalog
from tests.test_native_tool_calling import ScriptedClient, answer, run


@pytest.fixture
def fixed_clock(monkeypatch):
    original = temporal.make_snapshot
    monkeypatch.setattr(temporal, "make_snapshot", lambda now=None: original(datetime(2026, 10, 18, 17, 5, tzinfo=UTC)))


@pytest.mark.parametrize("instant,today,yesterday,tomorrow", [
    (datetime(2026, 10, 18, 16, 59, tzinfo=UTC), "2026-10-18", "2026-10-17", "2026-10-19"),
    (datetime(2026, 10, 18, 17, 0, tzinfo=UTC), "2026-10-19", "2026-10-18", "2026-10-20"),
    (datetime(2025, 12, 31, 17, 0, tzinfo=UTC), "2026-01-01", "2025-12-31", "2026-01-02"),
    (datetime(2024, 2, 28, 17, 0, tzinfo=UTC), "2024-02-29", "2024-02-28", "2024-03-01"),
])
def test_vietnam_calendar_boundaries(instant, today, yesterday, tomorrow):
    snapshot = temporal.make_snapshot(instant)
    assert [snapshot[key] for key in ("today", "yesterday", "tomorrow")] == [today, yesterday, tomorrow]
    assert snapshot["now"].endswith("+07:00")


@pytest.mark.parametrize("date_kind,expected", [("today", "19/10/2026"), ("yesterday", "18/10/2026"),
                                           ("tomorrow", "20/10/2026"), ("now", "00:05")])
def test_date_answers_are_rendered_by_server_not_generation(fixed_clock, date_kind, expected):
    client = ScriptedClient(scope_response=answer(json.dumps({"decision": "in_scope", "date_request": date_kind})))
    result, state = run(client, "Hỏi ngày giờ")
    assert expected in result["reply"] and "giờ Việt Nam" in result["reply"]
    assert result["source"] == "server_clock" and result["stop_reason"] == "server_clock"
    assert result["model_calls"] == 1 and not client.requests and not result["used_tools"]
    assert result["verifier_pass"] and state["history"][-1]["content"] == result["reply"]


def test_scope_generation_and_tools_share_one_turn_snapshot():
    old = ConversationState(session_id="clock", history=[{"role": "assistant", "content": "Hôm nay là 21/11/2025"}])
    with temporal.turn_time(datetime(2026, 10, 18, 17, 5, tzinfo=UTC)):
        first = temporal.current_time()
        scoped = scope_messages(old, "Hôm nay ngày mấy?")[0]["content"]
        generated = build_messages(old, "Giá Evo hôm nay?")[0]["content"]
        facts = lookup("Evo", ["price"])
        assert "2026-10-19" in scoped and "2026-10-19" in generated
        assert facts["temporal"]["as_of_date"] == first["today"]
        assert temporal.current_time() is first


def test_only_correct_complete_clock_values_are_exempted(fixed_clock):
    text = temporal.mask_clock_values("19/10/2026 18/10/2026 20/10/2026 21/11/2025 giá 19 VND")
    assert "19/10/2026" not in text and "21/11/2025" in text and "giá 19 VND" in text


def test_verifier_accepts_clock_date_but_rejects_invented_date(fixed_clock):
    from app.agent.tool_calling.evidence import TurnEvidence
    evidence = TurnEvidence.collect(ConversationState(session_id="clock-evidence"), "Ngày hiện tại?", [])
    assert evidence.check("Hôm nay là ngày 19/10/2026.")[0]
    assert not evidence.check("Hôm nay là ngày 21/11/2025.")[0]


def test_clock_refreshes_on_next_turn_instead_of_caching_date(monkeypatch):
    original = temporal.make_snapshot
    instants = iter([datetime(2026, 10, 18, 16, 59, tzinfo=UTC), datetime(2026, 10, 18, 17, 0, tzinfo=UTC)])
    monkeypatch.setattr(temporal, "make_snapshot", lambda now=None: original(next(instants)))
    response = answer('{"decision":"in_scope","date_request":"today"}')
    first, saved = run(ScriptedClient(scope_response=response), "Hôm nay ngày mấy?")
    second, _ = run(ScriptedClient(scope_response=response), "Bây giờ ngày mấy?", ConversationState.model_validate(saved))
    assert "18/10/2026" in first["reply"] and "19/10/2026" in second["reply"]


@pytest.mark.parametrize("start,end,today,expected", [
    ("2026-10-01", "2026-10-18", "2026-10-19", "expired"),
    ("2026-10-20", None, "2026-10-19", "future"),
    ("2026-10-01", "2026-10-19", "2026-10-19", "within_declared_period"),
    ("2026-10-01", None, "2026-10-19", "unknown"),
    (None, None, "2026-10-19", "unknown"),
    ("not-a-date", "bad", "2026-10-19", "unknown"),
    ("2026-10-20", "2026-10-18", "2026-10-19", "invalid"),
])
def test_price_period_has_no_assumed_open_ended_freshness(start, end, today, expected):
    assert price_period(start, end, today)["status"] == expected


def test_source_capture_date_is_not_todays_date_or_live_price(fixed_clock):
    data = lookup("Evo", ["price", "verification_date", "price_validity"])
    reply = render(data)
    assert "03/10/2026" in reply and "19/10/2026" in reply
    assert "chưa có xác nhận giá bán thực tế áp dụng hôm nay" in reply
    assert data["temporal"]["status"] == "unknown"
    client = ScriptedClient(scope_response=answer(json.dumps({"decision": "in_scope", "fact_request": {
        "model": "Evo", "configuration": None, "price_basis": "with_battery",
        "fields": ["price", "verification_date", "price_validity"]}})))
    result, _ = run(client, "Giá Evo hôm nay, xác minh ngày nào?")
    assert result["stop_reason"] == "vehicle_facts" and result["verifier_pass"]
    assert "03/10/2026" in result["reply"] and "19/10/2026" in result["reply"]


@pytest.mark.parametrize("end,expected", [("2026-10-18", "đã hết thời hạn"), (None, "chưa có dữ liệu xác nhận")])
def test_expiry_and_missing_source_date_are_visible(fixed_clock, monkeypatch, end, expected):
    rows = copy.deepcopy(catalog.catalog())
    row = next(r for r in rows if r["name"] == "Evo")
    offer = row["pricing"]["offers"][0]
    offer["effective_to"] = end
    if end is None:
        offer["amount_vnd"]["provenance"]["captured_at"] = None
    monkeypatch.setattr(catalog, "catalog", lambda: rows)
    assert expected in render(lookup("Evo", ["price", "verification_date"]))


def test_nested_policy_periods_are_annotated_without_changing_source(fixed_clock):
    source = {"policies": [{"effective_from": "2026-01-01", "effective_to": "2026-10-18"}],
              "captured_at": "2026-10-19"}
    result = temporal.annotate_periods(source)
    assert result["policies"][0]["temporal_validity"]["status"] == "expired"
    assert "temporal_validity" not in source["policies"][0]
    assert "temporal_validity" not in result  # Capture date is not an effective period.


def test_malformed_scope_is_retried_before_answering_from_server_clock(fixed_clock, monkeypatch):
    from app.config import get_settings
    monkeypatch.setattr(get_settings(), "llm_max_retries", 1)
    class RecoveringClient(ScriptedClient):
        async def complete(self, messages, tools, **options):
            if options.get("scope") and not self.scope_requests:
                self.scope_requests.append((messages, tools, options))
                return answer("invalid json"), {"input_tokens": 10, "output_tokens": 5}
            return await super().complete(messages, tools, **options)
    client = RecoveringClient(scope_response=answer('{"decision":"in_scope","date_request":"today"}'))
    result, _ = run(client, "Hôm nay ngày mấy?")
    assert result["stop_reason"] == "server_clock" and "19/10/2026" in result["reply"]
    assert result["model_calls"] == 2 and result["retry_count"] == 1
