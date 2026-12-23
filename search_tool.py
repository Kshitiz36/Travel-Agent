import os
from pathlib import Path

from dotenv import load_dotenv
import requests

load_dotenv(Path(__file__).resolve().parent / ".env")

SERPER_SEARCH_URL = "https://google.serper.dev/search"
_PLACEHOLDER_PREFIXES = ("your_", "replace_", "add_")


def _get_serper_api_key() -> str:
    key = os.getenv("SERPER_API_KEY", "").strip()
    if not key or key.lower().startswith(_PLACEHOLDER_PREFIXES):
        return ""
    return key


def is_search_configured() -> bool:
    """Return True if a non-placeholder SERPER_API_KEY is available."""
    return bool(_get_serper_api_key())


def serper_search(query: str, num_results: int = 5) -> str:
    """Run a real-time Google search via Serper and return compact Markdown results."""
    api_key = _get_serper_api_key()
    if not api_key or not query.strip():
        return ""

    try:
        response = requests.post(
            SERPER_SEARCH_URL,
            headers={
                "X-API-KEY": api_key,
                "Content-Type": "application/json",
            },
            json={"q": query.strip(), "num": num_results},
            timeout=10,
        )
        response.raise_for_status()
        data = response.json()
    except Exception as exc:
        return f"_Search unavailable for '{query}': {exc}_"

    lines: list[str] = []

    answer_box = data.get("answerBox") or {}
    if isinstance(answer_box, dict):
        answer = answer_box.get("answer") or answer_box.get("snippet")
        if answer:
            lines.append(f"- **Quick answer:** {answer}")

    organic = data.get("organic") or []
    for item in organic[:num_results]:
        title = (item.get("title") or "").strip()
        link = (item.get("link") or "").strip()
        snippet = (item.get("snippet") or "").strip()
        if title and link:
            entry = f"- [{title}]({link})"
            if snippet:
                entry += f" — {snippet}"
            lines.append(entry)

    return "\n".join(lines) if lines else "_No search results found._"


def search_many(queries: list[tuple[str, str]], num_results: int = 4) -> str:
    """Run multiple labeled searches and format them as a single prompt context block."""
    if not is_search_configured():
        return (
            "Real-time web search is NOT configured (missing SERPER_API_KEY in .env). "
            "Use general knowledge and clearly label prices, schedules, and details as estimates to verify."
        )

    sections: list[str] = []
    for label, query in queries:
        result = serper_search(query, num_results=num_results)
        if result:
            sections.append(f"### {label}\nQuery: `{query}`\n{result}")

    if not sections:
        return "No live search results were returned; clearly label details as estimates to verify."

    return "\n\n".join(sections)
