from app.llm.base import LLM
from app.llm.gemini import GeminiLLM


def get_llm() -> LLM:
    return GeminiLLM()  # later: choose by a settings.llm_provider value (Bedrock, Ollama)


__all__ = ["LLM", "GeminiLLM", "get_llm"]
