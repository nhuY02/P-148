"""CLI diagnostics must expose native failures and respect offline selection."""
import argparse
import logging
from types import SimpleNamespace

import pytest

from app import cli


def options(**overrides):
    return argparse.Namespace(**{"runtime": None, "offline": False, "debug": False, **overrides})


def commands(monkeypatch, *messages):
    iterator = iter(messages)
    monkeypatch.setattr("builtins.input", lambda _: next(iterator))


def result():
    return {
        "reply": "Câu dự phòng", "stop_reason": "verification_failed", "verifier_pass": False,
        "model_call_count": 3, "tool_steps": 1, "retry_count": 1,
        "used_tools": ["search_vehicles"], "latency_ms": 10,
    }


@pytest.mark.asyncio
async def test_native_shows_failure_and_hides_legacy_labels(monkeypatch, capsys):
    commands(monkeypatch, "30 triệu", "/quit")
    logger = logging.getLogger("app.agent.tool_calling.runtime")
    previous_level, previous_handlers = logger.level, list(logger.handlers)

    async def process(session, message, state):
        assert state["runtime"] == "native"
        logger.info("native_verification_failed failures=%s", ["unsupported_number:30"])
        return result(), {"runtime": "native", "total_model_calls": 3}

    assert await cli._chat_loop(options(), process, SimpleNamespace(agent_runtime="native", executor_model="test")) == 0
    output = capsys.readouterr().out
    assert "stop=verification_failed" in output
    assert "unsupported_number:30" in output
    assert "model_calls=3" in output and "repair=1" in output
    assert "Jev" not in output and "mask=" not in output and "intent=" not in output
    assert logger.level == previous_level and logger.handlers == previous_handlers


@pytest.mark.asyncio
async def test_reset_keeps_selected_runtime_and_replaces_session(monkeypatch):
    commands(monkeypatch, "Câu đầu", "/reset", "Câu tiếp", "/quit")
    seen = []

    async def process(session, message, state):
        seen.append((session, dict(state)))
        return result(), {"runtime": "native", "total_model_calls": 3}

    await cli._chat_loop(options(runtime="native"), process, SimpleNamespace(agent_runtime="legacy", executor_model="test"))
    assert seen[0][0] != seen[1][0]
    assert seen[0][1] == seen[1][1] == {"runtime": "native"}


@pytest.mark.asyncio
async def test_debug_shows_tool_errors_but_not_previous_turn_trace(monkeypatch, capsys):
    commands(monkeypatch, "Lượt lỗi", "Lượt tiếp", "/quit")
    calls = 0

    async def process(session, message, state):
        nonlocal calls
        calls += 1
        if calls == 1:
            logging.getLogger("app.agent.tool_calling.tool_executor").info(
                "native_tool_complete tool=get_vehicle status=invalid_arguments")
        return result(), {"runtime": "native"}

    await cli._chat_loop(options(debug=True), process, SimpleNamespace(agent_runtime="native", executor_model="test"))
    output = capsys.readouterr().out
    assert output.count("status=invalid_arguments") == 1
    assert "tokens_in=" in output


@pytest.mark.asyncio
async def test_status_help_unknown_commands_never_call_provider(monkeypatch, capsys):
    commands(monkeypatch, "/status", "/help", "/bad", "/quit")

    async def process(*args):
        raise AssertionError("Commands must not invoke runtime")

    await cli._chat_loop(options(), process, SimpleNamespace(agent_runtime="native", executor_model="test"))
    output = capsys.readouterr().out
    assert "model_calls_total=0" in output and "Lệnh không hợp lệ" in output


def test_offline_native_rejected_before_runtime_import():
    with pytest.raises(SystemExit) as exc:
        cli.main(["--offline", "--runtime", "native"])
    assert exc.value.code == 2


def test_offline_clears_provider_keys_for_entire_session_and_restores(monkeypatch):
    import app.config as config
    import app.graph as graph
    from app.nlu.classifier import UnavailableIntentClassifier

    cfg = SimpleNamespace(agent_runtime="native", executor_model="test", openai_api_key="test-key", typesafe_api_key="test-key")
    monkeypatch.setattr(config, "get_settings", lambda: cfg)
    original = graph.CLASSIFIER
    commands(monkeypatch, "Xin chào", "/quit")

    async def process(session, message, state):
        assert state["runtime"] == "legacy"
        assert cfg.openai_api_key == cfg.typesafe_api_key == ""
        assert isinstance(graph.CLASSIFIER, UnavailableIntentClassifier)
        return result(), {"runtime": "legacy"}

    monkeypatch.setattr(graph, "process", process)
    assert cli.main(["--offline"]) == 0
    assert cfg.openai_api_key == cfg.typesafe_api_key == "test-key"
    assert graph.CLASSIFIER is original
