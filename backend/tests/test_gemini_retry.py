"""Retry behaviour, tested without touching the network or burning quota.

The real API call is replaced by a fake that fails on purpose, and asyncio.sleep is
replaced by one that records the delay instead of waiting.
"""

import pytest
from google.genai import errors

from app.llm import gemini


class FakeResponse:
    text = "hello"


class FakeClient:
    """Stands in for genai.Client: client.aio.models.generate_content(...)"""

    def __init__(self, behaviour):
        self.calls = 0
        outer = self

        class _Models:
            async def generate_content(self, **kwargs):
                outer.calls += 1
                return behaviour(outer.calls)

        class _Aio:
            models = _Models()

        self.aio = _Aio()


def api_error(code: int) -> errors.APIError:
    return errors.APIError(code, {"error": {"code": code, "message": "boom"}})


@pytest.fixture
def sleeps(monkeypatch):
    recorded: list[float] = []

    async def fake_sleep(seconds):
        recorded.append(seconds)

    monkeypatch.setattr(gemini.asyncio, "sleep", fake_sleep)
    return recorded


def use_client(monkeypatch, behaviour) -> FakeClient:
    client = FakeClient(behaviour)
    monkeypatch.setattr(gemini, "get_client", lambda: client)
    return client


@pytest.mark.asyncio
async def test_retries_429_then_succeeds(monkeypatch, sleeps):
    def behaviour(n):
        if n < 3:
            raise api_error(429)
        return FakeResponse()

    client = use_client(monkeypatch, behaviour)

    assert await gemini.generate("hi") == "hello"
    assert client.calls == 3
    assert len(sleeps) == 2
    assert sleeps[0] <= 2 and sleeps[1] <= 4  # jitter stays under base * 2**attempt


@pytest.mark.asyncio
@pytest.mark.parametrize("code", [500, 503])
async def test_retries_server_errors(monkeypatch, sleeps, code):
    def behaviour(n):
        if n == 1:
            raise api_error(code)
        return FakeResponse()

    client = use_client(monkeypatch, behaviour)
    assert await gemini.generate("hi") == "hello"
    assert client.calls == 2


@pytest.mark.asyncio
@pytest.mark.parametrize("code", [400, 401, 403, 404])
async def test_does_not_retry_client_errors(monkeypatch, sleeps, code):
    def behaviour(n):
        raise api_error(code)

    client = use_client(monkeypatch, behaviour)

    with pytest.raises(errors.APIError):
        await gemini.generate("hi")
    assert client.calls == 1  # tried once, no retry
    assert sleeps == []       # and never waited


@pytest.mark.asyncio
async def test_gives_up_after_max_attempts_and_reraises(monkeypatch, sleeps):
    def behaviour(n):
        raise api_error(429)

    client = use_client(monkeypatch, behaviour)

    with pytest.raises(errors.APIError) as info:
        await gemini.generate("hi")
    assert info.value.code == 429
    assert client.calls == gemini.MAX_ATTEMPTS
    assert len(sleeps) == gemini.MAX_ATTEMPTS - 1  # no sleep after the final failure


def test_backoff_is_capped():
    assert all(0 <= gemini.backoff_delay(20) <= gemini.MAX_DELAY for _ in range(200))


def test_missing_key_gives_clear_error(monkeypatch):
    monkeypatch.setattr(gemini, "_client", None)
    monkeypatch.setattr(gemini.settings, "gemini_api_key", "")
    with pytest.raises(gemini.MissingApiKeyError, match="GEMINI_API_KEY"):
        gemini.get_client()
