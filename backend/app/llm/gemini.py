"""Gemini provider with retry on rate limits (HTTP 429) and transient server errors.

Retry rules (see docs/learning/04-gemini-and-retries.md, Part 5):
  1. retry only errors that may succeed later: 429, 500, 503
  2. cap the number of attempts
  3. cap the delay
  4. add jitter, so many clients do not retry at the same instant
  5. use asyncio.sleep, never time.sleep (that would freeze the whole event loop)
  6. after the last attempt, re-raise so the caller knows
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
        _client = genai.Client(api_key=settings.gemini_api_key)
    return _client


def backoff_delay(attempt: int) -> float:
    """Full-jitter exponential backoff: a random wait between 0 and min(cap, base * 2**attempt)."""
    return random.uniform(0, min(MAX_DELAY, BASE_DELAY * 2**attempt))


async def generate(prompt: str, *, temperature: float = 0.2) -> str:
    client = get_client()
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            response = await client.aio.models.generate_content(
                model=settings.gemini_model,
                contents=prompt,
                config=types.GenerateContentConfig(temperature=temperature),
            )
            return response.text or ""
        except errors.APIError as exc:
            if exc.code not in RETRYABLE_CODES or attempt == MAX_ATTEMPTS:
                raise  # a 400/401/404 will never succeed; or we are out of attempts

            delay = backoff_delay(attempt)
            logger.warning(
                "Gemini error %s (attempt %d/%d), retrying in %.1fs",
                exc.code, attempt, MAX_ATTEMPTS, delay,
            )
            await asyncio.sleep(delay)
    raise RuntimeError("unreachable")  # the loop always returns or raises


class GeminiLLM:
    """Implements the LLM protocol from app.llm.base."""

    async def generate(self, prompt: str, *, temperature: float = 0.2) -> str:
        return await generate(prompt, temperature=temperature)
