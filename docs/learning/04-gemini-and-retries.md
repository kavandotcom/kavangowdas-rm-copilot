# 04. Calling Gemini, and Retrying on Rate Limits

**Goal of this file:** by the end you can make a Gemini call from Python, understand why it sometimes fails with HTTP 429, and write a retry function that handles it correctly. You'll also know how to put it behind a small interface so you can swap providers later.

**Contents**
1. How an LLM API call works
2. Get a key and make your first call
3. What can go wrong: HTTP status codes
4. Rate limits (why 429 happens)
5. Retrying: exponential backoff with jitter
6. Writing the retry function
7. Testing the retry without hitting the real API
8. The provider wrapper (`app/llm/`)
9. Exercises
10. Check yourself

---

## 1. How an LLM API call works

An LLM API is a web service. Your code sends an HTTP request containing a prompt; the service sends back generated text. Nothing magical.

```
your code  --(HTTPS: model + prompt + settings)-->  Google
your code  <--(HTTPS: generated text + token usage)--  Google
```

Vocabulary:
- **Model:** which LLM to use (e.g. a Gemini Flash model). Bigger = smarter, slower, costlier.
- **Prompt / contents:** the input text.
- **Token:** the unit the model reads and writes, roughly ¾ of an English word. "Hello world" ≈ 2-3 tokens. Limits and prices are counted in tokens.
- **Temperature:** randomness. `0` is nearly deterministic, ideal for SQL generation. Around `0.7+` is more varied, better for creative writing.
- **API key:** a secret string identifying your account. Treat it like a password.

---

## 2. Get a key and make your first call

### Step 1: create a key
1. Go to Google AI Studio and sign in.
2. Create an API key (free tier).
3. Copy it.

### Step 2: store it safely
Never put the key in code and never commit it. Put it in the repo-root `.env` (already git-ignored, and read by [backend/app/core/config.py](../../backend/app/core/config.py)):

```
GEMINI_API_KEY=your-key-here
```

Add the field to `Settings`:
```python
class Settings(BaseSettings):
    ...
    gemini_api_key: str
    gemini_model: str = "gemini-flash-latest"   # verify the model name in AI Studio
```
`pydantic-settings` matches `GEMINI_API_KEY` in `.env` to `gemini_api_key` (case-insensitive). If the variable is missing, the app refuses to start with a clear error, which is what you want.

Check the git safety net:
```bash
git check-ignore -v .env      # should print the .gitignore rule that ignores it
```

### Step 3: install the SDK
```bash
cd backend
uv add google-genai
```

### Step 4: first call
Create a scratch script `backend/scratch_gemini.py`:

```python
import asyncio
from google import genai
from app.core.config import settings

client = genai.Client(api_key=settings.gemini_api_key)

async def main():
    response = await client.aio.models.generate_content(
        model=settings.gemini_model,
        contents="Explain what a database index is in one sentence.",
    )
    print(response.text)
    print(response.usage_metadata)       # token counts

asyncio.run(main())
```
Run: `uv run python scratch_gemini.py`

You should get one sentence of text, plus something like `prompt_token_count=11 candidates_token_count=28 total_token_count=39`.

Notes:
- `client.aio` is the async interface (use it in FastAPI). `client.models.generate_content(...)` without `.aio` is the blocking version.
- Check the model name in AI Studio; names change over time. If you get a 404 "model not found", that's the cause.

### Controlling temperature
```python
from google.genai import types

response = await client.aio.models.generate_content(
    model=settings.gemini_model,
    contents="Write a SQL query counting employees per location.",
    config=types.GenerateContentConfig(temperature=0.0),
)
```

---

## 3. What can go wrong: HTTP status codes

Every HTTP response has a numeric status. The first digit tells you who is at fault:

| Code | Meaning | Whose fault | Retry? |
| --- | --- | --- | --- |
| 200 | success | | |
| 400 | invalid request (bad parameter, prompt too long) | you | **No**: same request fails again |
| 401 / 403 | bad or missing key, no permission | you | **No** |
| 404 | model name doesn't exist | you | **No** |
| **429** | **too many requests**: you exceeded a rate limit | you (temporarily) | **Yes, after waiting** |
| 500 | server error | Google | Yes |
| 503 | service overloaded / unavailable | Google | Yes |

The rule: retry only errors that **may succeed if you try again later** (429, 500, 503). Retrying a 400 or 401 just wastes time and quota, because nothing changes.

In the `google-genai` SDK these arrive as exceptions:
```python
from google.genai import errors

try:
    ...
except errors.APIError as exc:      # base class
    print(exc.code)                 # 429
    print(exc.message)
```
`errors.ClientError` covers 4xx, `errors.ServerError` covers 5xx; both inherit from `errors.APIError`.

---

## 4. Rate limits (why 429 happens)

Free tiers cap how much you can use. Typical limits (check current numbers in AI Studio, they change):
- **RPM:** requests per minute
- **TPM:** tokens per minute
- **RPD:** requests per day

Imagine a limit of 10 requests per minute and your eval script sends 30 as fast as it can:

```
t=0s    requests 1..10   -> 200 OK
t=1s    request 11       -> 429 Too Many Requests
t=1s    request 12       -> 429
...
t=60s   limit window resets
```

Two kinds of 429:
- **Per-minute:** waiting a few seconds to a minute fixes it. Retrying helps.
- **Per-day:** you've used your daily quota. Retrying within the day will never work. A good wrapper gives up after a bounded number of attempts and reports clearly, instead of looping forever. (Your Ollama fallback exists for exactly this.)

Running eval suites (Stage 1 has 60 questions, each possibly several LLM calls) will hit these limits, which is why the README says rate limits "teach retries and caching".

---

## 5. Retrying: exponential backoff with jitter

### Bad idea 1: retry immediately
```python
while True:
    try: return await call()
    except RateLimit: continue        # hammer the API
```
You're still over the limit, you spam the server, and you may burn through attempts in a millisecond.

### Bad idea 2: wait a fixed time
```python
await asyncio.sleep(2)
```
Better, but if the real recovery time is 40 seconds you waste all your attempts.

### Better: exponential backoff
Wait **longer after each failure**, doubling each time. That quickly finds the right waiting scale without a fixed guess.

| Attempt | Wait before retry (base 1s) |
| --- | --- |
| 1 failed | 1 s |
| 2 failed | 2 s |
| 3 failed | 4 s |
| 4 failed | 8 s |
| 5 failed | 16 s |

Formula: `delay = min(cap, base * 2 ** attempt)`. The `cap` (say 30 s) stops it growing forever.

### Plus jitter
Suppose 100 clients all hit the limit at the same moment. With plain exponential backoff they all wait exactly 4 s and all retry at the same instant, so they all fail together again. The problem repeats forever (a "thundering herd").

**Jitter** adds randomness so retries spread out. The simplest form, called *full jitter*:

```python
delay = random.uniform(0, min(cap, base * 2 ** attempt))
```
Instead of "exactly 4 s", each client waits somewhere between 0 and 4 s. Retries are now spread across time.

### Respect the server's hint
Some 429 responses say how long to wait (a `Retry-After` header, or a retry delay in the error details). If provided, wait at least that long. In your first version, backoff alone is fine; add the hint later if you find it in the error payload.

### The checklist for a correct retry
1. Retry **only** retryable errors (429, 500, 503).
2. Cap the **number of attempts**.
3. Cap the **maximum delay**.
4. Add **jitter**.
5. In async code use `await asyncio.sleep(...)`, **never** `time.sleep(...)`. `time.sleep` freezes the whole event loop, so your FastAPI app can't serve any other request while one call waits.
6. After the last attempt, re-raise the error so the caller knows.

---

## 6. Writing the retry function

Put it in `backend/app/llm/gemini.py`.

```python
import asyncio
import logging
import random

from google import genai
from google.genai import errors, types

from app.core.config import settings

logger = logging.getLogger(__name__)

RETRYABLE_CODES = {429, 500, 503}
MAX_ATTEMPTS = 5
BASE_DELAY = 1.0
MAX_DELAY = 30.0

_client = genai.Client(api_key=settings.gemini_api_key)


async def generate(prompt: str, *, temperature: float = 0.2) -> str:
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            response = await _client.aio.models.generate_content(
                model=settings.gemini_model,
                contents=prompt,
                config=types.GenerateContentConfig(temperature=temperature),
            )
            return response.text or ""
        except errors.APIError as exc:
            retryable = exc.code in RETRYABLE_CODES
            if not retryable or attempt == MAX_ATTEMPTS:
                raise                                   # give up: let caller handle it

            delay = random.uniform(0, min(MAX_DELAY, BASE_DELAY * 2**attempt))
            logger.warning(
                "Gemini error %s (attempt %d/%d), retrying in %.1fs",
                exc.code, attempt, MAX_ATTEMPTS, delay,
            )
            await asyncio.sleep(delay)
    raise RuntimeError("unreachable")
```

Trace it with a 429 on attempts 1 and 2, success on attempt 3:

```
attempt 1 -> 429, retryable, attempt != 5, sleep ~U(0, 2)
attempt 2 -> 429, retryable, sleep ~U(0, 4)
attempt 3 -> success, return text
```

Trace with a 400:
```
attempt 1 -> 400, not retryable -> raise immediately (no waiting, no more attempts)
```

Trace with 429 five times: attempt 5 fails, `attempt == MAX_ATTEMPTS`, so it raises. The caller (your API) can turn that into a friendly message such as "The AI service is busy, try again shortly."

**Alternative with `tenacity`:** the same logic can be written with a decorator:

```python
from tenacity import retry, retry_if_exception, stop_after_attempt, wait_random_exponential

def _is_retryable(exc: BaseException) -> bool:
    return isinstance(exc, errors.APIError) and exc.code in RETRYABLE_CODES

@retry(retry=retry_if_exception(_is_retryable),
       wait=wait_random_exponential(multiplier=1, max=30),
       stop=stop_after_attempt(5),
       reraise=True)
async def generate(prompt: str) -> str: ...
```
Write the manual version first so you understand what the decorator is hiding.

---

## 7. Testing the retry without hitting the real API

You can't reliably make Google return 429 on demand, and you don't want tests to burn quota. Instead, replace the network call with a fake that fails on purpose.

First make the client easy to replace. Test file `backend/tests/test_gemini_retry.py`:

```python
import pytest
from google.genai import errors

from app.llm import gemini


class FakeResponse:
    text = "hello"


def make_api_error(code: int) -> errors.APIError:
    return errors.APIError(code, {"error": {"code": code, "message": "boom"}})


@pytest.mark.asyncio
async def test_retries_429_then_succeeds(monkeypatch):
    calls = {"n": 0}

    async def fake_generate_content(**kwargs):
        calls["n"] += 1
        if calls["n"] < 3:
            raise make_api_error(429)
        return FakeResponse()

    sleeps = []

    async def fake_sleep(seconds):
        sleeps.append(seconds)             # record instead of really waiting

    monkeypatch.setattr(gemini._client.aio.models, "generate_content", fake_generate_content)
    monkeypatch.setattr(gemini.asyncio, "sleep", fake_sleep)

    assert await gemini.generate("hi") == "hello"
    assert calls["n"] == 3
    assert len(sleeps) == 2
    assert sleeps[1] <= 4                   # second delay is capped by 2**2


@pytest.mark.asyncio
async def test_does_not_retry_400(monkeypatch):
    calls = {"n": 0}

    async def fake_generate_content(**kwargs):
        calls["n"] += 1
        raise make_api_error(400)

    monkeypatch.setattr(gemini._client.aio.models, "generate_content", fake_generate_content)

    with pytest.raises(errors.APIError):
        await gemini.generate("hi")
    assert calls["n"] == 1                  # tried once, no retry
```

What the test teaches:
- `monkeypatch` swaps a function for the duration of one test.
- The fake `sleep` makes the test instant and lets you check the delays.
- The assertions encode the rules from Part 5 (retry 429, don't retry 400).

Check the exact constructor of `errors.APIError` in the installed SDK version (`uv run python -c "from google.genai import errors; help(errors.APIError)"`); adjust `make_api_error` if it differs. This is a small thing you should confirm yourself rather than trust blindly.

---

## 8. The provider wrapper (`app/llm/`)

The README plans Gemini now, Bedrock in Stage 6 and Ollama as an offline backup. If your agent code imports `google.genai` everywhere, swapping means editing everything.

Instead, define a minimal interface that the rest of the app depends on:

```python
# backend/app/llm/base.py
from typing import Protocol

class LLM(Protocol):
    async def generate(self, prompt: str, *, temperature: float = 0.2) -> str: ...
```

```python
# backend/app/llm/gemini.py
class GeminiLLM:
    async def generate(self, prompt: str, *, temperature: float = 0.2) -> str:
        ...   # the retry code from Part 6
```

```python
# backend/app/llm/__init__.py
from app.llm.base import LLM
from app.llm.gemini import GeminiLLM

def get_llm() -> LLM:
    return GeminiLLM()          # later: choose by settings.llm_provider
```

The rest of the app calls `get_llm().generate("...")` and never mentions Gemini. When you add Bedrock, you write a second class with the same method and change `get_llm()`. A `Protocol` means "anything with this method counts", with no inheritance needed.

Don't over-engineer: one method, one implementation is enough for Stage 0. You'll add streaming and structured output later when you actually need them.

---

## 9. Exercises

1. **First call.** Run the scratch script. Print the response text and token counts. Make the prompt longer and watch `prompt_token_count` rise.
2. **Temperature.** Ask "Give me a name for a bench-management tool" 3 times at `temperature=0` and 3 times at `1.0`. Compare how much the answers vary.
3. **Cause a 400.** Pass an invalid model name or a negative `max_output_tokens`. Which exception and code do you get? Confirm your function doesn't retry it.
4. **Delay table.** Without calling any API, write a loop that prints `random.uniform(0, min(30, 2**attempt))` for attempts 1-8, three times each. Note how the range grows and how the cap kicks in.
5. **Fake 429.** Write the tests from Part 7 and make them pass.
6. **Real 429 (optional).** Fire 30 concurrent requests with `asyncio.gather` and watch your logs show retries. If you hit the daily limit, you'll see the function give up after 5 attempts. That's the correct behaviour.

---

## 10. Check yourself

**Q1. What does HTTP 429 mean, and should you retry it?**
"Too many requests", a rate limit. Yes, after waiting, because the condition is temporary.

**Q2. Why not retry a 400?**
The request itself is invalid, so repeating it gives the same error. You'd only waste time and quota.

**Q3. What is exponential backoff?**
Waiting longer after each failure (typically doubling), up to a cap.

**Q4. What problem does jitter solve?**
Without it, many clients back off to the same times and retry in sync, colliding again. Randomising spreads the retries.

**Q5. Why `asyncio.sleep` instead of `time.sleep`?**
`time.sleep` blocks the entire event loop, freezing all other requests. `asyncio.sleep` yields so other work continues.

**Q6. Why cap both attempts and delay?**
Capping attempts prevents infinite loops (for example when the daily quota is gone). Capping the delay prevents absurdly long waits.

**Q7. Where should the API key live, and what protects it?**
In the git-ignored `.env`, loaded through `Settings`. Never in code or git history.

**Q8. Why wrap Gemini behind a `generate()` interface?**
So the agent code doesn't depend on one provider, and adding Bedrock or Ollama touches one place.

**Q9. Why test retries with a fake client?**
Real 429s can't be triggered on demand, and tests shouldn't consume quota or wait real seconds.
