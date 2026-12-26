import asyncio
from google import genai
from google.genai import types
from app.core.config import settings

client = genai.Client(
    api_key=settings.gemini_api_key,
    http_options=types.HttpOptions(
        retry_options=types.HttpRetryOptions(
            attempts=5, initial_delay=1.0, max_delay=30.0
        )
    ),
)

async def main():
    response = await client.aio.interactions.create(
        model=settings.gemini_model,
        input="Explain what a database index is in one sentence.",
    )
    print(response.output_text)
    print(response.usage)                # token counts

asyncio.run(main())
