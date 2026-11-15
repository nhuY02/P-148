"""Optional Langfuse instrumentation. No prompts, answers, arguments or customer IDs."""

import asyncio
import functools
import inspect
import logging
import math
import threading
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from urllib.parse import urlsplit

import httpx

from app.config import get_settings
from app.telemetry import current_request_id

logger = logging.getLogger(__name__)
_client = None
_lock = threading.Lock()


def _mask(*, data, **_):
    allowed = {"request_id", "model_calls", "tool_steps", "retry_count", "verifier_pass", "total_tokens", "cost_usd"}
    if isinstance(data, dict):
        return {key: value for key, value in data.items() if key in allowed}
    return None if data is None else "[omitted]"


def configured():
    cfg = get_settings()
    try:
        url = urlsplit(cfg.langfuse_base_url)
        hostname = url.hostname
    except ValueError:
        return False
    valid_url = (
        url.scheme == "https"
        or (cfg.app_env != "production" and url.scheme == "http" and hostname in {"localhost", "127.0.0.1"})
    ) and bool(hostname)
    return bool(
        cfg.langfuse_enabled
        and cfg.langfuse_public_key
        and cfg.langfuse_secret_key
        and valid_url
        and not url.username
        and not url.password
        and not url.query
        and not url.fragment
    )


def client():
    global _client
    if not configured():
        return None
    with _lock:
        if _client is None:
            from langfuse import Langfuse
            from opentelemetry.sdk.trace import TracerProvider

            cfg = get_settings()
            _client = Langfuse(
                public_key=cfg.langfuse_public_key,
                secret_key=cfg.langfuse_secret_key,
                base_url=cfg.langfuse_base_url.rstrip("/"),
                environment=cfg.app_env,
                timeout=3,
                flush_at=20,
                flush_interval=5,
                debug=False,
                tracer_provider=TracerProvider(),
                # Defense in depth: automatic I/O capture is never allowed.
                mask=_mask,
                should_export_span=lambda span: span.name.startswith("advisor."),
            )
    return _client


def number(value):
    return (
        value
        if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value >= 0
        else None
    )


def update(observation, **values):
    if observation is not None:
        try:
            observation.update(**values)
        except Exception:
            logger.warning("langfuse_update_unavailable")


@contextmanager
def operation(name, *, kind="span", model=None):
    manager = observation = None
    try:
        api = client()
        if api is not None:
            manager = api.start_as_current_observation(
                name=name,
                as_type=kind,
                model=model,
                metadata={"request_id": current_request_id()} if name == "advisor.turn" else None,
            )
            observation = manager.__enter__()
    except Exception:
        manager = None
        logger.warning("langfuse_initialization_unavailable")
    try:
        yield observation
    except BaseException as error:
        update(
            observation,
            level="WARNING" if isinstance(error, asyncio.CancelledError) else "ERROR",
            status_message="cancelled" if isinstance(error, asyncio.CancelledError) else "operation_failed",
        )
        raise
    finally:
        if manager is not None:
            try:
                # Do not send exception text/stack: those may contain provider payloads.
                manager.__exit__(None, None, None)
            except Exception:
                logger.warning("langfuse_export_unavailable")


def traced(name, *, kind="span", model_setting=None):
    """Wrap sync/async paths without letting SDK errors change business results."""

    def decorate(function):
        def finish(observation, result):
            if name == "advisor.turn":
                metrics = result[0]
                metadata = {
                    key: metrics[key]
                    for key in ("model_calls", "tool_steps", "retry_count", "verifier_pass")
                    if key in metrics and isinstance(metrics[key], (int, float, bool))
                }
                metadata["request_id"] = current_request_id()
                inputs, outputs = number(metrics.get("input_tokens")), number(metrics.get("output_tokens"))
                metadata["total_tokens"] = inputs + outputs if inputs is not None and outputs is not None else None
                metadata["cost_usd"] = number(metrics.get("cost_usd"))
                update(
                    observation,
                    metadata=metadata,
                    level="WARNING" if metrics.get("verifier_pass") is False else "DEFAULT",
                )
            elif (
                kind == "tool"
                and isinstance(result, dict)
                and result.get("status") in {"unavailable", "invalid_arguments", "blocked"}
            ):
                update(observation, level="WARNING", status_message="tool_incomplete")
            elif kind == "generation" and isinstance(result, tuple) and len(result) == 2:
                usage = result[1]
                if isinstance(usage, dict):
                    details = {
                        label: int(usage[key])
                        for key, label in (("input_tokens", "input"), ("output_tokens", "output"))
                        if number(usage.get(key)) is not None
                    }
                    if details:
                        update(observation, usage_details=details)

        def model():
            return getattr(get_settings(), model_setting) if model_setting else None

        if inspect.iscoroutinefunction(function):

            @functools.wraps(function)
            async def async_wrapper(*args, **kwargs):
                with operation(name, kind=kind, model=model()) as observation:
                    result = await function(*args, **kwargs)
                    try:
                        finish(observation, result)
                    except Exception:
                        logger.warning("langfuse_metrics_unavailable")
                    return result

            return async_wrapper

        @functools.wraps(function)
        def sync_wrapper(*args, **kwargs):
            with operation(name, kind=kind, model=model()) as observation:
                result = function(*args, **kwargs)
                try:
                    finish(observation, result)
                except Exception:
                    logger.warning("langfuse_metrics_unavailable")
                return result

        return sync_wrapper

    return decorate


def shutdown():
    global _client
    if _client is not None:
        try:
            _client.shutdown()
        except Exception:
            logger.warning("langfuse_shutdown_unavailable")
        finally:
            _client = None


def _timestamp(value):
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return parsed if parsed.tzinfo is not None else parsed.replace(tzinfo=UTC)
    except (ValueError, AttributeError, TypeError):
        return None


def _row(item):
    start, end = _timestamp(item.get("startTime")), _timestamp(item.get("endTime"))
    metadata = item.get("metadata") if isinstance(item.get("metadata"), dict) else {}
    # Deliberate allowlist: never proxy Langfuse I/O, metadata, user or session data.
    return {
        "id": item.get("id") if isinstance(item.get("id"), str) else "",
        "started_at": start.isoformat() if start else None,
        "duration_ms": max(0, (end - start).total_seconds() * 1000) if start and end else None,
        "level": item.get("level") if item.get("level") in {"DEFAULT", "DEBUG", "WARNING", "ERROR"} else "DEFAULT",
        "tokens": number(metadata.get("total_tokens")),
        "cost_usd": number(metadata.get("cost_usd")),
    }


async def dashboard():
    cfg = get_settings()
    result = {
        "enabled": cfg.langfuse_enabled,
        "configured": configured(),
        "state": "not_configured",
        "environment": cfg.app_env,
        "window_hours": 24,
        "limit": 50,
        "items": [],
        "has_more": False,
    }
    if not cfg.langfuse_enabled:
        return {**result, "state": "disabled"}
    if not result["configured"]:
        return result
    now = datetime.now(UTC)
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(6, connect=2), follow_redirects=False) as api:
            response = await api.get(
                cfg.langfuse_base_url.rstrip("/") + "/api/public/v2/observations",
                auth=(cfg.langfuse_public_key, cfg.langfuse_secret_key),
                params={
                    "name": "advisor.turn",
                    "environment": cfg.app_env,
                    "isRootObservation": "true",
                    "fromStartTime": (now - timedelta(hours=24)).isoformat(),
                    "toStartTime": now.isoformat(),
                    "fields": "core,basic,metadata",
                    "limit": 50,
                },
            )
            response.raise_for_status()
            data = response.json()
            if not isinstance(data, dict) or not isinstance(data.get("data"), list):
                raise ValueError("invalid_provider_response")
            rows = [
                _row(item)
                for item in data["data"][:50]
                if isinstance(item, dict)
                and item.get("name") == "advisor.turn"
                and item.get("environment") == cfg.app_env
            ]
            return {
                **result,
                "state": "connected",
                "items": rows,
                "has_more": bool((data.get("meta") or {}).get("cursor")),
            }
    except httpx.HTTPStatusError as error:
        state = "invalid_credentials" if error.response.status_code in {401, 403} else "unavailable"
        return {**result, "state": state}
    except Exception:
        return {**result, "state": "unavailable"}
