"""The minimal interface the rest of the app depends on.

Agent code calls `get_llm().generate(...)` and never imports `google.genai`, so adding
Bedrock or Ollama later means writing one more class with the same method.
"""

from typing import Protocol


class LLM(Protocol):
    async def generate(self, prompt: str, *, temperature: float = 0.2) -> str: ...
