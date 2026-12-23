from functools import lru_cache
import os
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI

load_dotenv(Path(__file__).resolve().parent / ".env")

DEFAULT_MODEL = "gemini-2.5-flash-lite"


def _extract_text(content: Any) -> str:
    """Normalize LangChain message content (str or list of blocks) to plain text."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts: list[str] = []
        for item in content:
            if isinstance(item, str):
                parts.append(item)
            elif isinstance(item, dict) and "text" in item:
                parts.append(str(item["text"]))
            else:
                parts.append(str(item))
        return "\n".join(parts)
    return str(content)


@lru_cache(maxsize=1)
def get_llm() -> ChatGoogleGenerativeAI:
    """Create and cache the Gemini chat model using environment variables."""
    api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    if not api_key:
        raise ValueError(
            "Missing API key. Set GEMINI_API_KEY (or GOOGLE_API_KEY) in your .env file."
        )
    model_name = os.getenv("MODEL", DEFAULT_MODEL).strip()
    return ChatGoogleGenerativeAI(
        model=model_name,
        google_api_key=api_key.strip(),
        temperature=0.3,
    )


def invoke_llm(prompt: str) -> str:
    """Invoke the configured LLM and return its response as plain text."""
    response = get_llm().invoke(prompt)
    return _extract_text(response.content if hasattr(response, "content") else response)
