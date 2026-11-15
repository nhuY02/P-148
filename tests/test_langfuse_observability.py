"""Offline integration, privacy, failure isolation and admin authorization checks."""

import asyncio
import json
from uuid import uuid4

import httpx
import pytest
from fastapi.testclient import TestClient

from app import observability as obs
from app.config import get_settings
from app.main import app
from app.persistence import SessionLocal, UserRow, init_db
from app.services.auth import create_access_token, register_access_session


@pytest.fixture(autouse=True)
def settings(monkeypatch):
    cfg = get_settings()
    for key, value in {
        "langfuse_enabled": True,
        "langfuse_public_key": "pk-lf-fixture",
        "langfuse_secret_key": "sk-lf-fixture",
        "langfuse_base_url": "https://langfuse.example.test",
        "app_env": "production",
    }.items():
        monkeypatch.setattr(cfg, key, value)
    monkeypatch.setattr(obs, "_client", None)
    return cfg


class Span:
    def __init__(self):
        self.updates = []

    def update(self, **kwargs):
        self.updates.append(kwargs)


class Recorder:
    def __init__(self):
        self.starts, self.exits, self.spans = [], [], []

    def start_as_current_observation(self, **kwargs):
        self.starts.append(kwargs)
        owner = self

        class Manager:
            def __enter__(self):
                span = Span()
                owner.spans.append(span)
                return span

            def __exit__(self, *args):
                owner.exits.append(args)

        return Manager()


def test_disabled_never_constructs_sdk(settings, monkeypatch):
    settings.langfuse_enabled = False
    assert obs.client() is None

    @obs.traced("advisor.tool")
    def work(secret):
        return secret

    assert work("private") == "private"


@pytest.mark.parametrize(
    "url", ["http://remote.example", "https://key:secret@example.com", "https://example.com?secret=abc", "not-a-url"]
)
def test_unsafe_provider_urls_are_not_configured(settings, url):
    settings.langfuse_base_url = url
    assert not obs.configured()


@pytest.mark.asyncio
async def test_async_turn_sends_metrics_only_and_retains_result(monkeypatch):
    recorder = Recorder()
    monkeypatch.setattr(obs, "client", lambda: recorder)

    @obs.traced("advisor.turn")
    async def turn(message, state):
        return {
            "reply": message,
            "verifier_pass": True,
            "model_calls": 1,
            "input_tokens": 4,
            "output_tokens": 6,
            "cost_usd": None,
        }, state

    result = await turn("private phone 0912345678", {"token": "secret-token"})
    assert result[0]["reply"].startswith("private")
    exported = json.dumps([recorder.starts, [s.updates for s in recorder.spans]])
    assert "0912345678" not in exported and "secret-token" not in exported
    assert recorder.spans[0].updates[0]["metadata"]["total_tokens"] == 10


@pytest.mark.asyncio
async def test_error_and_cancel_preserved_without_exception_payload(monkeypatch):
    for error in [ValueError("sensitive provider response"), asyncio.CancelledError("private")]:
        recorder = Recorder()
        monkeypatch.setattr(obs, "client", lambda: recorder)

        @obs.traced("advisor.turn")
        async def fail():
            raise error

        with pytest.raises(type(error)) as caught:
            await fail()
        assert caught.value is error
        assert recorder.exits == [(None, None, None)]
        assert "sensitive" not in json.dumps(recorder.spans[0].updates)


def test_sdk_failure_cannot_break_business_result(monkeypatch):
    def broken():
        raise RuntimeError("private credentials")

    monkeypatch.setattr(obs, "client", broken)

    @obs.traced("advisor.tool")
    def work():
        return 123

    assert work() == 123


def mock_provider(monkeypatch, handler):
    original = httpx.AsyncClient
    monkeypatch.setattr(
        obs.httpx, "AsyncClient", lambda **kwargs: original(**kwargs, transport=httpx.MockTransport(handler))
    )


@pytest.mark.asyncio
async def test_dashboard_restricts_fields_environment_and_window(monkeypatch):
    def handler(request):
        assert request.url.path == "/api/public/v2/observations"
        assert request.url.params["name"] == "advisor.turn"
        assert request.url.params["environment"] == "production"
        assert request.url.params["limit"] == "50"
        assert "io" not in request.url.params["fields"].split(",")
        assert request.headers["authorization"].startswith("Basic ")
        item = {
            "id": "safe-id",
            "name": "advisor.turn",
            "environment": "production",
            "level": "WARNING",
            "startTime": "2026-10-20T00:00:00Z",
            "endTime": "2026-10-20T00:00:01Z",
            "input": "private input",
            "output": "private answer",
            "userId": "customer@example.com",
            "metadata": {"total_tokens": 20, "cost_usd": None, "password": "private"},
        }
        return httpx.Response(
            200, json={"data": [item, {**item, "environment": "development"}], "meta": {"cursor": "next"}}
        )

    mock_provider(monkeypatch, handler)
    result = await obs.dashboard()
    assert result["state"] == "connected" and len(result["items"]) == 1 and result["has_more"]
    assert result["items"][0]["duration_ms"] == 1000
    assert result["items"][0]["tokens"] == 20
    assert result["items"][0]["cost_usd"] is None
    assert "private" not in json.dumps(result) and "customer@example.com" not in json.dumps(result)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "status,state",
    [(401, "invalid_credentials"), (403, "invalid_credentials"), (429, "unavailable"), (503, "unavailable")],
)
async def test_provider_errors_are_sanitized(monkeypatch, status, state):
    mock_provider(monkeypatch, lambda request: httpx.Response(status, text="sensitive provider error"))
    result = await obs.dashboard()
    assert result["state"] == state
    assert "sensitive" not in json.dumps(result)


@pytest.mark.asyncio
async def test_unconfigured_and_disabled_make_no_requests(settings):
    settings.langfuse_secret_key = ""
    assert (await obs.dashboard())["state"] == "not_configured"
    settings.langfuse_enabled = False
    assert (await obs.dashboard())["state"] == "disabled"


@pytest.mark.parametrize("role,expected", [(None, 401), ("customer", 403), ("staff", 403), ("admin", 200)])
def test_dashboard_admin_only(settings, role, expected):
    settings.langfuse_enabled = False
    init_db()
    headers = {}
    if role:
        uid = uuid4().hex
        email = uid + "@example.test"
        token, _ = create_access_token(uid, email, role)
        with SessionLocal.begin() as db:
            db.add(UserRow(id=uid, email=email, hashed_password="unused", role=role))
            register_access_session(token, db)
        headers["Authorization"] = "Bearer " + token
    with TestClient(app) as api:
        response = api.get("/api/v1/admin/ai-monitoring", headers=headers)
    assert response.status_code == expected
    if role == "admin":
        assert response.json()["state"] == "disabled"
        assert "sk-lf" not in response.text and "pk-lf" not in response.text


def test_real_sdk_exports_nested_spans_and_usage_without_content(monkeypatch):
    from langfuse import Langfuse
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

    exporter = InMemorySpanExporter()
    api = Langfuse(
        public_key="pk-lf-" + uuid4().hex,
        secret_key="test-only",
        tracer_provider=TracerProvider(),
        span_exporter=exporter,
        mask=obs._mask,
    )
    monkeypatch.setattr(obs, "client", lambda: api)

    @obs.traced("advisor.model", kind="generation", model_setting="executor_model")
    def generate(raw_prompt):
        return "private response", {"input_tokens": 5, "output_tokens": 7}

    @obs.traced("advisor.turn")
    def turn():
        generate("private prompt")
        return {"input_tokens": 5, "output_tokens": 7, "verifier_pass": True, "cost_usd": None}, {}

    turn()
    api.flush()
    spans = exporter.get_finished_spans()
    assert len(spans) == 2
    root = next(span for span in spans if span.name == "advisor.turn")
    child = next(span for span in spans if span.name == "advisor.model")
    assert child.parent.span_id == root.context.span_id
    encoded = json.dumps([dict(span.attributes) for span in spans], default=str)
    assert "private prompt" not in encoded and "private response" not in encoded
    assert json.loads(child.attributes["langfuse.observation.usage_details"]) == {"input": 5, "output": 7}
    assert json.loads(root.attributes["langfuse.observation.metadata.total_tokens"]) == 12
    assert "langfuse.observation.metadata.cost_usd" not in root.attributes
    api.shutdown()
