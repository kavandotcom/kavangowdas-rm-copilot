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


@pytest.fixture(autouse=True)
def no_fallback_by_default(monkeypatch):
    """The retry tests below are about ONE model; fallback behaviour has its own tests."""
    monkeypatch.setattr(gemini.settings, "gemini_fallback_model", "")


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


@pytest.mark.asyncio
async def test_hung_request_times_out_and_is_retried(monkeypatch, sleeps):
    """A request that never answers raises no error; the timeout turns it into a retryable one."""
    import asyncio

    monkeypatch.setattr(gemini, "REQUEST_TIMEOUT", 0.05)
    calls = {"n": 0}

    class HangingThenOk:
        class aio:
            class models:
                @staticmethod
                async def generate_content(**kwargs):
                    calls["n"] += 1
                    if calls["n"] == 1:
                        await asyncio.Event().wait()  # never answers (not sleep: the fixture fakes asyncio.sleep)
                    return FakeResponse()

    monkeypatch.setattr(gemini, "get_client", lambda: HangingThenOk())

    assert await gemini.generate("hi") == "hello"
    assert calls["n"] == 2
    assert len(sleeps) == 1


@pytest.mark.asyncio
async def test_always_hanging_gives_up(monkeypatch, sleeps):
    import asyncio

    monkeypatch.setattr(gemini, "REQUEST_TIMEOUT", 0.01)

    class Hang:
        class aio:
            class models:
                @staticmethod
                async def generate_content(**kwargs):
                    await asyncio.Event().wait()  # never answers

    monkeypatch.setattr(gemini, "get_client", lambda: Hang())
    with pytest.raises(asyncio.TimeoutError):
        await gemini.generate("hi")
    assert len(sleeps) == gemini.MAX_ATTEMPTS - 1


def test_backoff_is_capped():
    assert all(0 <= gemini.backoff_delay(20) <= gemini.MAX_DELAY for _ in range(200))


def test_missing_key_gives_clear_error(monkeypatch):
    monkeypatch.setattr(gemini, "_client", None)
    monkeypatch.setattr(gemini.settings, "gemini_api_key", "")
    with pytest.raises(gemini.MissingApiKeyError, match="GEMINI_API_KEY"):
        gemini.get_client()


# ---------------------------------------------------------------- fallback model
class ModelAwareClient:
    """Fake client whose behaviour depends on which model is asked for."""

    def __init__(self, by_model):
        self.by_model = by_model          # {model_name: callable(call_number) -> response or raises}
        self.models_called: list[str] = []
        outer = self

        class _Models:
            async def generate_content(self, **kwargs):
                model = kwargs["model"]
                outer.models_called.append(model)
                return outer.by_model[model](outer.models_called.count(model))

        class _Aio:
            models = _Models()

        self.aio = _Aio()


def always_fail(code):
    def behaviour(n):
        raise api_error(code)
    return behaviour


def ok(n):
    return FakeResponse()


def setup_models(monkeypatch, by_model, primary="primary-model", fallback="fallback-model"):
    monkeypatch.setattr(gemini.settings, "gemini_model", primary)
    monkeypatch.setattr(gemini.settings, "gemini_fallback_model", fallback)
    client = ModelAwareClient(by_model)
    monkeypatch.setattr(gemini, "get_client", lambda: client)
    return client


@pytest.mark.asyncio
async def test_falls_back_when_primary_keeps_failing(monkeypatch, sleeps):
    client = setup_models(monkeypatch, {"primary-model": always_fail(503), "fallback-model": ok})

    assert await gemini.generate("hi") == "hello"
    # primary used all its attempts, then the fallback answered on its first try
    assert client.models_called == ["primary-model"] * gemini.MAX_ATTEMPTS + ["fallback-model"]


@pytest.mark.asyncio
async def test_fallback_not_used_when_primary_succeeds(monkeypatch, sleeps):
    client = setup_models(monkeypatch, {"primary-model": ok, "fallback-model": always_fail(500)})

    assert await gemini.generate("hi") == "hello"
    assert client.models_called == ["primary-model"]


@pytest.mark.asyncio
async def test_no_fallback_for_client_errors(monkeypatch, sleeps):
    """A 400 is our own mistake; another model would fail the same way."""
    client = setup_models(monkeypatch, {"primary-model": always_fail(400), "fallback-model": ok})

    with pytest.raises(errors.APIError) as info:
        await gemini.generate("hi")
    assert info.value.code == 400
    assert client.models_called == ["primary-model"]


@pytest.mark.asyncio
async def test_error_from_fallback_is_raised_when_both_fail(monkeypatch, sleeps):
    client = setup_models(monkeypatch, {"primary-model": always_fail(503), "fallback-model": always_fail(429)})

    with pytest.raises(errors.APIError) as info:
        await gemini.generate("hi")
    assert info.value.code == 429  # the last failure, from the fallback model
    assert client.models_called.count("fallback-model") == gemini.MAX_ATTEMPTS


@pytest.mark.asyncio
async def test_empty_or_same_fallback_means_no_fallback(monkeypatch, sleeps):
    client = setup_models(monkeypatch, {"primary-model": always_fail(503)}, fallback="primary-model")

    with pytest.raises(errors.APIError):
        await gemini.generate("hi")
    assert client.models_called == ["primary-model"] * gemini.MAX_ATTEMPTS
