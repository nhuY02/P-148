import os
import secrets
from unittest.mock import AsyncMock

# Never use local secrets, tracing or production persistence during pytest.
os.environ["OPENAI_API_KEY"] = ""
os.environ["TYPESAFE_API_KEY"] = ""
os.environ["AGENT_RUNTIME"] = "legacy"
os.environ["DATABASE_URL"] = "sqlite://"
os.environ["JWT_SECRET_KEY"] = secrets.token_urlsafe(48)
os.environ["LANGSMITH_TRACING"] = "false"
os.environ["LANGCHAIN_TRACING_V2"] = "false"
os.environ["LANGFUSE_ENABLED"] = "false"

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

# Settings ignores empty environment values, so a blank env var alone can
# otherwise fall through to credentials in .env. Clear before graph import.
from app.config import get_settings

get_settings().openai_api_key = ""
get_settings().typesafe_api_key = ""
get_settings().native_faq_enabled = False  # Existing suites isolate the native model loop; FAQ has its own suite.
get_settings().native_window_quota_enabled = False  # Durable quota is enabled explicitly in quota integration tests.

from app.main import app
from tests.provider_tripwire import provider_tripwire

_provider_guard = None
_provider_counter = None


def pytest_configure(config):
    """Install an active boundary guard for every final offline pytest gate."""
    global _provider_guard, _provider_counter
    _provider_guard = provider_tripwire()
    _provider_counter = _provider_guard.__enter__()


def pytest_sessionfinish(session, exitstatus):
    global _provider_guard
    attempts = _provider_counter.external_provider_attempts
    print(f"external_provider_attempts={attempts}")
    if attempts:
        session.exitstatus = 1
    _provider_guard.__exit__(None, None, None)
    _provider_guard = None


@pytest_asyncio.fixture
async def client():
    """Async HTTP client for testing API endpoints."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest.fixture
def mock_llm():
    """Mock LLM to avoid calling OpenAI during tests.

    Usage in test:
        def test_something(mock_llm):
            # LLM calls will return mock response instead of hitting OpenAI
            ...
    """
    mock = AsyncMock()
    mock.ainvoke.return_value = AsyncMock(content="Mocked LLM response")
    return mock
