"""Gemini provider with retry on rate limits (HTTP 429) and transient server errors.

Retry rules (see docs/learning/04-gemini-and-retries.md, Part 5):
  1. retry only errors that may succeed later: 429, 500, 503
  2. cap the number of attempts
  3. cap the delay
  4. add jitter, so many clients do not retry at the same instant
  5. use asyncio.sleep, never time.sleep (that would freeze the whole event loop)
  6. after the last attempt, re-raise so the caller knows

Also: every request has a timeout. A request that never answers raises no error, so
without a timeout there would be nothing to retry and the caller would hang forever.
A timeout is treated like a 503: wait, then try again.

If the primary model is still failing after all its attempts, one more round is tried on
the fallback model (settings.gemini_fallback_model).
"""

import asyncio
import logging
import random

from google import genai
from google.genai import errors, types

from app.core.config import settings

logger = logging.getLogger(__name__)

RETRYABLE_CODES = {429, 500, 503}
MAX_ATTEMPTS = 5
BASE_DELAY = 1.0   # seconds
MAX_DELAY = 30.0   # seconds
REQUEST_TIMEOUT = 30.0  # seconds to wait for one answer before giving up on that attempt


class MissingApiKeyError(RuntimeError):
    """GEMINI_API_KEY is not set, so no call can be made."""


_client: genai.Client | None = None


def get_client() -> genai.Client:
    """Create the SDK client on first use, so importing this module never needs a key."""
    global _client
    if _client is None:
        if not settings.gemini_api_key:
            raise MissingApiKeyError(
                "GEMINI_API_KEY is not set. Create a key in Google AI Studio and add "
                "GEMINI_API_KEY=... to the repo-root .env file."
            )
        _client = genai.Client(
            api_key=settings.gemini_api_key,
            http_options=types.HttpOptions(api_version=settings.gemini_api_version),
        )
    return _client


def backoff_delay(attempt: int) -> float:
    """Full-jitter exponential backoff: a random wait between 0 and min(cap, base * 2**attempt)."""
    return random.uniform(0, min(MAX_DELAY, BASE_DELAY * 2**attempt))


def _is_retryable(exc: Exception) -> bool:
    return isinstance(exc, asyncio.TimeoutError) or (
        isinstance(exc, errors.APIError) and exc.code in RETRYABLE_CODES
    )


async def _generate_with_retry(client: genai.Client, model: str, prompt: str, temperature: float) -> str:
    """Call ONE model, retrying transient failures. Raises when out of attempts."""
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            response = await asyncio.wait_for(
                client.aio.models.generate_content(
                    model=model,
                    contents=prompt,
                    config=types.GenerateContentConfig(temperature=temperature),
                ),
                timeout=REQUEST_TIMEOUT,
            )
            return response.text or ""
        except (errors.APIError, asyncio.TimeoutError) as exc:
            if not _is_retryable(exc) or attempt == MAX_ATTEMPTS:
                raise  # a 400/401/404 will never succeed; or we are out of attempts

            code = exc.code if isinstance(exc, errors.APIError) else "timeout"
            delay = backoff_delay(attempt)
            logger.warning(
                "Gemini %s error %s (attempt %d/%d), retrying in %.1fs",
                model, code, attempt, MAX_ATTEMPTS, delay,
            )
            await asyncio.sleep(delay)
    raise RuntimeError("unreachable")  # the loop always returns or raises


async def generate(prompt: str, *, temperature: float = 0.2) -> str:
    """Try the primary model (with retries); if it keeps failing transiently, try the fallback."""
    client = get_client()
    primary, fallback = settings.gemini_model, settings.gemini_fallback_model
    try:
        return await _generate_with_retry(client, primary, prompt, temperature)
    except (errors.APIError, asyncio.TimeoutError) as exc:
        # Only a *transient* failure justifies another model. A 400/401 is our mistake and
        # a different model would not fix it.
        if not fallback or fallback == primary or not _is_retryable(exc):
            raise
        logger.warning("Primary model %s kept failing (%r); falling back to %s", primary, exc, fallback)
        return await _generate_with_retry(client, fallback, prompt, temperature)


class GeminiLLM:
    """Implements the LLM protocol from app.llm.base."""

    async def generate(self, prompt: str, *, temperature: float = 0.2) -> str:
        return await generate(prompt, temperature=temperature)
