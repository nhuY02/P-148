"""Transient retries, shared budgets, privacy and safe recovery without external calls."""
import asyncio
import json
import logging
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from email.utils import format_datetime

import httpx
import pytest
from openai import APIConnectionError, RateLimitError

from app.agent.tool_calling import runtime
from app.agent.tool_calling.resilience import classify_failure, retry_delay, trace_context
from app.agent.tool_calling.registry import build_registry
from app.config import get_settings
from app.nlu.schema import ConversationState
from tests.test_native_tool_calling import ScriptedClient, answer, run, tool
from tests.test_vehicle_fact_answers import planned


class ScopeSequence(ScriptedClient):
    def __init__(self, *outcomes, responses=()):
        super().__init__(*responses)
        self.outcomes = iter(outcomes)
        self.attempts = 0

    async def complete(self, messages, tools, **options):
        if not options.get("scope"):
            return await super().complete(messages, tools, **options)
        self.attempts += 1
        result = next(self.outcomes)
        if isinstance(result, Exception):
            raise result
        return result, {"input_tokens": 10, "output_tokens": 5}


@pytest.fixture(autouse=True)
def policy(monkeypatch):
    cfg = get_settings()
    for field, value in {"native_faq_enabled": False, "agent_model_max_retries": 2,
                         "agent_retry_initial_delay": .25, "agent_retry_max_delay": 2,
                         "agent_max_rounds": 6, "llm_max_retries": 1}.items():
        monkeypatch.setattr(cfg, field, value)
    waits = []
    async def sleep(delay):
        waits.append(delay)
    monkeypatch.setattr(runtime, "retry_sleep", sleep)
    return cfg, waits


def http_error(status, retry_after=None):
    request = httpx.Request("POST", "https://offline.invalid")
    response = httpx.Response(status, request=request,
        headers={"Retry-After": retry_after} if retry_after else {})
    return httpx.HTTPStatusError("private diagnostic 0901234567", request=request, response=response)


@pytest.mark.parametrize("failure", [TimeoutError("private"), httpx.ConnectError("private"),
    APIConnectionError(request=httpx.Request("POST", "https://offline.invalid")), http_error(503), http_error(429)])
def test_transient_scope_recovers_without_generating_facts(failure, policy):
    client = ScopeSequence(failure, planned())
    result, _ = run(client, "Giá và tầm chạy Evo?")
    assert result["stop_reason"] == "vehicle_facts" and result["verifier_pass"]
    assert "24,100,000 VND" in result["reply"] and "83 km" in result["reply"]
    assert result["model_calls"] == 2 and result["transport_retry_count"] == 1
    assert result["retry_count"] == 1 and not client.requests
    assert policy[1] == [.25]
    assert result["input_tokens"] is None and result["cost_usd"] is None  # No fabricated failed-request usage.


def test_backoff_increases_and_stops_after_two_retries(policy):
    client = ScopeSequence(*(TimeoutError("private") for _ in range(3)))
    result, _ = run(client)
    assert client.attempts == 3 and policy[1] == [.25, .5]
    assert result["model_calls"] == 3 and result["transport_retry_count"] == 2
    assert result["stop_reason"] == "scope_unavailable" and not result["verifier_pass"]


@pytest.mark.parametrize("failure", [http_error(400), http_error(401), http_error(403), http_error(404),
    http_error(422), ValueError("private"), RuntimeError("private"), httpx.UnsupportedProtocol("private")])
def test_permanent_or_programming_errors_are_not_retried(failure, policy):
    client = ScopeSequence(failure)
    result, _ = run(client)
    assert client.attempts == result["model_calls"] == 1
    assert result["transport_retry_count"] == 0 and policy[1] == []


def test_insufficient_provider_credit_is_not_a_temporary_rate_limit(policy):
    response = httpx.Response(429,request=httpx.Request("POST","https://offline.invalid"))
    failure = RateLimitError("private",response=response,body={"code":"insufficient_quota"})
    assert not classify_failure(failure).retryable
    result, _ = run(ScopeSequence(failure))
    assert result["model_calls"] == 1 and policy[1] == []


def test_retry_after_is_respected_or_stops_instead_of_retrying_early(policy):
    result, _ = run(ScopeSequence(http_error(429, "1"), planned()))
    assert result["verifier_pass"] and policy[1] == [1]
    policy[1].clear()
    result, _ = run(ScopeSequence(http_error(429, "60")))
    assert result["model_calls"] == 1 and policy[1] == []


def test_retry_after_http_date_and_invalid_values(policy):
    future = format_datetime(datetime.now(UTC) + timedelta(seconds=60), usegmt=True)
    failure = classify_failure(http_error(503, future))
    assert 58 <= failure.retry_after <= 60
    for value in ("nan", "inf", "-1", "not-a-date"):
        assert classify_failure(http_error(503, value)).retry_after == 0
    assert retry_delay(policy[0], 10, classify_failure(http_error(503))) == 2


def test_deadline_and_call_budget_prevent_retry(policy, monkeypatch):
    cfg, waits = policy
    monkeypatch.setattr(cfg,"agent_turn_timeout",.1)
    result, _ = run(ScopeSequence(TimeoutError()))
    assert result["model_calls"] == 1 and waits == []
    monkeypatch.setattr(cfg,"agent_turn_timeout",90)
    monkeypatch.setattr(cfg,"agent_max_rounds",1)
    monkeypatch.setattr(cfg,"llm_max_retries",0)
    result, _ = run(ScopeSequence(TimeoutError(),TimeoutError(),planned()))
    assert result["model_calls"] == 2 and result["transport_retry_count"] == 1


def test_slow_attempt_has_its_own_timeout(policy, monkeypatch):
    cfg, waits = policy
    monkeypatch.setattr(cfg,"llm_timeout_seconds",.01)
    class Slow(ScriptedClient):
        async def complete(self,*args,**kwargs):
            await asyncio.Event().wait()
    result, _ = run(Slow())
    assert result["model_calls"] == 3 and waits == [.25,.5]


def test_cancellation_is_propagated_without_retry(policy):
    class Cancelled(ScriptedClient):
        async def complete(self,*args,**kwargs):
            raise asyncio.CancelledError()
    with pytest.raises(asyncio.CancelledError):
        run(Cancelled())
    assert policy[1] == [] and trace_context.get() == "-"


def test_tool_selection_network_retry_executes_the_read_once(policy):
    registry=build_registry()
    calls=[]
    base=registry["get_vehicle"]
    def read(**args):
        calls.append(args)
        return base.handler(**args)
    registry[base.name]=replace(base,handler=read)
    client=ScriptedClient(httpx.ConnectError("private"),answer(None,tool("get_vehicle",{"model_name":"Evo"})),answer("Chị muốn tìm hiểu thêm phần nào?"))
    # Match the actual registry schema, independent of its parameter naming.
    field=next(k for k in base.schema.model_fields if k in {"model","model_name"})
    client.responses=iter([httpx.ConnectError("private"),answer(None,tool("get_vehicle",{field:"Evo"})),answer("Chị muốn tìm hiểu thêm phần nào?")])
    result, _=run(client,registry=registry)
    assert len(calls)==1 and result["transport_retry_count"]==1


def test_diagnostics_correlate_attempts_but_exclude_customer_content(caplog,policy):
    caplog.set_level(logging.INFO)
    secret="0901234567 secret-password private-email@example.test"
    result, _=run(ScopeSequence(httpx.ConnectError(secret),planned()),message=secret)
    events=[json.loads(record.message.split("advisor_diagnostic ",1)[1]) for record in caplog.records if "advisor_diagnostic " in record.message]
    assert {e["event"] for e in events}>={"model_attempt_failed","model_retry_scheduled","tool_complete","turn_complete"}
    assert len({e["trace_id"] for e in events})==1 and events[0]["trace_id"]!="-"
    assert "0901234567" not in caplog.text and "secret-password" not in caplog.text and "private-email" not in caplog.text
    assert result["verifier_pass"] and trace_context.get()=="-"


def test_read_failure_reason_is_distinct_from_missing_product_data(caplog,policy):
    caplog.set_level(logging.INFO)
    registry=build_registry()
    def unavailable(**args):
        raise OSError("private contact 0901234567")
    spec=registry["get_vehicle_facts"]
    registry[spec.name]=replace(spec,handler=unavailable)
    result, _=run(ScopeSequence(planned()),registry=registry)
    assert result["stop_reason"]=="vehicle_fact_unavailable"
    assert '"reason": "tool_failed"' in caplog.text and '"error_type": "OSError"' in caplog.text
    assert "0901234567" not in caplog.text
