"""Test-only tripwire at Agent V2 and embedding provider construction boundaries."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import ExitStack, contextmanager
from dataclasses import dataclass
from unittest.mock import patch

import openai

try:
    from src.agent.llm import gateway
except ImportError:
    gateway = None


@dataclass
class ProviderAttemptCounter:
    external_provider_attempts: int = 0

    def assert_zero(self) -> None:
        assert self.external_provider_attempts == 0, (
            f"external_provider_attempts={self.external_provider_attempts}"
        )


@contextmanager
def provider_tripwire() -> Iterator[ProviderAttemptCounter]:
    """Block SDK client construction even when a real-looking key is configured.

    Offline gateway doubles and deliberately injected unit-test clients do not
    construct an external client and therefore remain usable. The counter is
    inspected after the run because production catches provider errors safely.
    """
    counter = ProviderAttemptCounter()

    def blocked_provider(*args: object, **kwargs: object) -> None:
        counter.external_provider_attempts += 1
        raise RuntimeError("external provider invocation blocked by test tripwire")

    with ExitStack() as stack:
        if gateway is not None:
            stack.enter_context(patch.object(gateway, "AsyncOpenAI", blocked_provider))
        stack.enter_context(patch.object(openai, "AsyncOpenAI", blocked_provider))
        stack.enter_context(patch.object(openai, "OpenAI", blocked_provider))
        yield counter
