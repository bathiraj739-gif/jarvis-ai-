"""News updates via NewsAPI."""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional

import requests

from config import NEWSAPI_API_KEY


class NewsError(RuntimeError):
    """Raised when NewsAPI lookup fails."""


@dataclass
class NewsArticle:
    title: str
    description: str
    url: str
    source: str


NEWS_ENDPOINT = "https://newsapi.org/v2/top-headlines"


def get_top_headlines(country: str = "us", category: Optional[str] = None, limit: int = 5) -> List[NewsArticle]:
    """Return the top N headlines for a given country/category."""
    if not NEWSAPI_API_KEY:
        raise NewsError("NEWSAPI_API_KEY is not set.")

    params = {
        "apiKey": NEWSAPI_API_KEY,
        "country": country,
        "pageSize": limit,
    }
    if category:
        params["category"] = category

    try:
        resp = requests.get(NEWS_ENDPOINT, params=params, timeout=10)
    except Exception as exc:  # noqa: BLE001
        raise NewsError(f"NewsAPI request failed: {exc}") from exc

    if resp.status_code != 200:
        raise NewsError(f"NewsAPI HTTP {resp.status_code}: {resp.text[:200]}")

    data = resp.json()
    if data.get("status") != "ok":
        raise NewsError(f"NewsAPI returned error: {data.get('message')}")

    articles: List[NewsArticle] = []
    for art in data.get("articles", [])[:limit]:
        articles.append(
            NewsArticle(
                title=str(art.get("title", "")),
                description=str(art.get("description", "") or ""),
                url=str(art.get("url", "")),
                source=str((art.get("source") or {}).get("name", "")),
            )
        )
    return articles


__all__ = ["NewsArticle", "NewsError", "get_top_headlines"]
