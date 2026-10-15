"""Tamil ↔ English translation using Google Cloud Translation API (v2)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

import requests

from config import env_str


class TranslationError(RuntimeError):
    """Raised when translation fails."""


@dataclass
class TranslationResult:
    source_language: str
    target_language: str
    original_text: str
    translated_text: str


TRANSLATE_ENDPOINT = "https://translation.googleapis.com/language/translate/v2"


def _get_translate_api_key() -> str:
    key = env_str("GOOGLE_TRANSLATE_API_KEY")
    if not key:
        raise TranslationError("GOOGLE_TRANSLATE_API_KEY is not set in the environment.")
    return key


def translate_text(text: str, target_language: Literal["en", "ta"], source_language: str | None = None) -> TranslationResult:
    """Translate text using Google Cloud Translation v2 REST API."""
    if not text:
        raise TranslationError("Text to translate is required.")

    api_key = _get_translate_api_key()
    params = {"key": api_key}
    payload: dict = {"q": text, "target": target_language}
    if source_language:
        payload["source"] = source_language

    try:
        resp = requests.post(TRANSLATE_ENDPOINT, params=params, json=payload, timeout=10)
    except Exception as exc:  # noqa: BLE001
        raise TranslationError(f"Translate request failed: {exc}") from exc

    if resp.status_code != 200:
        raise TranslationError(f"Translate HTTP {resp.status_code}: {resp.text[:200]}")

    data = resp.json()
    translations = (data.get("data") or {}).get("translations") or []
    if not translations:
        raise TranslationError("No translation returned from API.")

    t = translations[0]
    detected_source = t.get("detectedSourceLanguage", source_language or "")
    translated_text = t.get("translatedText", "")

    return TranslationResult(
        source_language=str(detected_source or ""),
        target_language=target_language,
        original_text=text,
        translated_text=str(translated_text),
    )


def tamil_to_english(text: str) -> TranslationResult:
    return translate_text(text, target_language="en", source_language="ta")


def english_to_tamil(text: str) -> TranslationResult:
    return translate_text(text, target_language="ta", source_language="en")


__all__ = ["TranslationResult", "TranslationError", "tamil_to_english", "english_to_tamil", "translate_text"]
