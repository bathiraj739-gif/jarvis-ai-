"""Web search via SerpAPI, summarized with Groq."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

import requests

from config import GROQ_API_KEY, GROQ_MODEL, SERPAPI_API_KEY

logger = logging.getLogger(__name__)

try:
    from groq import Groq  # type: ignore
except Exception:  # noqa: BLE001
    Groq = None  # type: ignore[assignment,misc]


class WebSearchError(RuntimeError):
    """Raised when web search or summarization fails."""


@dataclass
class SearchResult:
    title: str
    url: str
    snippet: str


@dataclass
class WebSearchSummary:
    query: str
    results: List[SearchResult]
    summary: str


SERPAPI_ENDPOINT = "https://serpapi.com/search"


def _run_serpapi_search(query: str, num_results: int = 5) -> List[SearchResult]:
    if not SERPAPI_API_KEY:
        raise WebSearchError("SERPAPI_API_KEY is not set in the environment.")

    params = {
        "engine": "google",
        "q": query,
        "api_key": SERPAPI_API_KEY,
        "num": num_results,
    }
    try:
        resp = requests.get(SERPAPI_ENDPOINT, params=params, timeout=15)
    except Exception as exc:  # noqa: BLE001
        raise WebSearchError(f"SerpAPI request failed: {exc}") from exc

    if resp.status_code != 200:
        raise WebSearchError(f"SerpAPI HTTP {resp.status_code}: {resp.text[:200]}")

    data = resp.json()
    organic = data.get("organic_results") or []
    results: List[SearchResult] = []
    for item in organic[:num_results]:
        results.append(
            SearchResult(
                title=str(item.get("title", "")),
                url=str(item.get("link", "")),
                snippet=str(item.get("snippet", "")),
            )
        )
    return results


def _summarize_with_groq(query: str, results: List[SearchResult]) -> str:
    if Groq is None:
        raise WebSearchError("groq Python client is required for summarization. Install with `pip install groq`.")
    if not GROQ_API_KEY:
        raise WebSearchError("GROQ_API_KEY is not set in the environment.")

    client = Groq(api_key=GROQ_API_KEY)
    bullets = "\n".join(f"- {r.title}: {r.snippet} ({r.url})" for r in results)
    content = f"User query: {query}\n\nTop results:\n{bullets}"

    try:
        completion = client.chat.completions.create(  # type: ignore[call-arg]
            model=GROQ_MODEL or "llama-3.3-70b-versatile",
            messages=[
                {
                    "role": "system",
                    "content": "You are a concise web research assistant. Summarize the results in 3–5 bullet points.",
                },
                {"role": "user", "content": content},
            ],
            temperature=0.3,
        )
    except Exception as exc:  # noqa: BLE001
        raise WebSearchError(f"Groq summarization failed: {exc}") from exc

    text = completion.choices[0].message.content or ""
    return text.strip()


def web_search(query: str, num_results: int = 5) -> WebSearchSummary:
    """Run a SerpAPI search and summarize with Groq."""
    if not query:
        raise WebSearchError("Search query is required.")

    results = _run_serpapi_search(query=query, num_results=num_results)
    summary_text = _summarize_with_groq(query=query, results=results) if results else "No results found."
    return WebSearchSummary(query=query, results=results, summary=summary_text)


__all__ = ["web_search", "WebSearchSummary", "SearchResult", "WebSearchError"]
