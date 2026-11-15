"""Bounded transient-error policy and content-free diagnostic events."""
import json
import logging
import math
import re
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from contextvars import ContextVar
from dataclasses import dataclass

import httpx
from openai import APIConnectionError, APIStatusError, APITimeoutError
from app.telemetry import current_request_id

trace_context = ContextVar("advisor_trace", default="-")
logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)


@dataclass(frozen=True)
class Failure:
    reason: str
    retryable: bool
    http_status: int | None = None
    retry_after: float = 0


def classify_failure(exc: Exception) -> Failure:
    if isinstance(exc, (TimeoutError, httpx.TimeoutException, APITimeoutError)):
        return Failure("timeout", True)
    if isinstance(exc, APIConnectionError):
        return Failure("connection_error", True)
    if isinstance(exc, (httpx.UnsupportedProtocol, httpx.LocalProtocolError)):
        return Failure("provider_request_rejected", False)
    if isinstance(exc, httpx.TransportError):
        return Failure("connection_error", True)
    if isinstance(exc, (APIStatusError, httpx.HTTPStatusError)):
        response = exc.response
        status = response.status_code
        # Payment/account restrictions are not a temporary rate limit.
        code = getattr(exc, "code", None)
        if isinstance(code, str) and code in {"insufficient_quota", "billing_hard_limit_reached", "billing_not_active", "account_deactivated"}:
            return Failure("provider_account_limit", False, status)
        raw_delay = response.headers.get("retry-after", "")
        try:
            delay = float(raw_delay)
            if not math.isfinite(delay) or delay < 0:
                delay = 0
        except ValueError:
            try:
                date = parsedate_to_datetime(raw_delay)
                delay = max(0, (date - datetime.now(UTC)).total_seconds())
            except (ValueError, TypeError, OverflowError):
                delay = 0
        retryable = status in {408, 429, 500, 502, 503, 504}
        reason = "rate_limited" if status == 429 else "provider_temporary_error" if retryable else "provider_request_rejected"
        return Failure(reason, retryable, status, delay)
    return Failure("invalid_model_response" if isinstance(exc, ValueError) else "unexpected_error", False)


def retry_delay(cfg, retry_index: int, failure: Failure) -> float:
    return max(min(cfg.agent_retry_initial_delay * 2 ** retry_index, cfg.agent_retry_max_delay), failure.retry_after)


def audit(event: str, **fields):
    allowed = {"stage", "attempt", "call_sequence", "reason", "failure_reason", "http_status", "error_type", "status",
               "delay_seconds", "duration_ms", "model_calls", "tool_steps", "transport_retries", "tool", "retry_index"}
    payload = {key: value for key, value in fields.items() if key in allowed}
    request_id = current_request_id()
    payload.update(event=event, trace_id=trace_context.get(),
                   request_id=request_id if re.fullmatch(r"[0-9a-fA-F-]{16,64}", request_id) else "-")
    logger.info("advisor_diagnostic %s", json.dumps(payload, ensure_ascii=True, sort_keys=True))
