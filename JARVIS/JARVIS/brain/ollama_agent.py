"""
JARVIS Offline Brain — Ollama LLM Agent
Connects to local Ollama server. Fully OFFLINE - no internet required.
"""
from __future__ import annotations

import logging
import time
from dataclasses import dataclass
from typing import List, Mapping, Sequence, Optional

import requests

logger = logging.getLogger(__name__)

# Global cache to prevent slow connection attempts on every request
_OLLAMA_CACHE = {
    "is_available": None,
    "last_checked": 0.0,
}
OLLAMA_CACHE_TTL = 60.0  # seconds


def is_ollama_available(base_url: str = "http://localhost:11434", timeout: float = 1.0) -> bool:
    """Check if Ollama server is reachable, caching result for 60 seconds if offline."""
    now = time.time()
    if _OLLAMA_CACHE["is_available"] is False:
        if now - _OLLAMA_CACHE["last_checked"] < OLLAMA_CACHE_TTL:
            return False

    try:
        r = requests.get(base_url, timeout=timeout)
        available = (r.status_code == 200)
    except Exception:
        available = False

    _OLLAMA_CACHE["is_available"] = available
    _OLLAMA_CACHE["last_checked"] = now
    return available


def _get_best_model() -> str:
    """Query Ollama and return the best available model name."""
    if not is_ollama_available():
        return "llama3.2:3b"
    try:
        r = requests.get("http://localhost:11434/api/tags", timeout=1.0)
        models = r.json().get("models", [])
        if not models:
            return "llama3.2:3b"
        preferred = ["llama3.2:1b", "llama3.2:3b", "phi3", "llama3.1", "llama3", "mistral"]
        names = [m["name"] for m in models]
        for pref in preferred:
            for name in names:
                if name.startswith(pref):
                    logger.info("[Ollama] Auto-selected model: %s", name)
                    return name
        return names[0]
    except Exception:
        return "llama3.2:3b"


@dataclass
class OllamaAgentConfig:
    """Configuration for the local Ollama LLM agent."""
    model: str = ""   # Empty = auto-detect
    base_url: str = "http://localhost:11434/api/chat"


class OllamaAgentError(RuntimeError):
    """Raised when Ollama chat completions fail."""


class OllamaAgent:
    """Offline LLM wrapper for Ollama. Fully private, no internet needed."""

    def __init__(self, config: Optional[OllamaAgentConfig] = None) -> None:
        self._config = config or OllamaAgentConfig()
        if not self._config.model:
            self._config.model = _get_best_model()
        logger.info("[Ollama] Configured model: %s", self._config.model)

    def complete(
        self,
        messages: Sequence[Mapping[str, str]],
        system_prompt: str,
        timeout: float = 15.0,
        retries: int = 1,
    ) -> str:
        """Run a local chat completion via Ollama with timeout and 1 retry."""
        if not is_ollama_available():
            raise OllamaAgentError("Ollama server is offline on localhost:11434")

        payload = {
            "model": self._config.model,
            "messages": [{"role": "system", "content": system_prompt}] + list(messages),
            "stream": False,
            "options": {
                "temperature": 0.3,
                "num_predict": 200,
            }
        }

        last_error = None
        for attempt in range(retries + 1):
            try:
                logger.debug("[Ollama] Request attempt %d to %s", attempt + 1, self._config.base_url)
                response = requests.post(self._config.base_url, json=payload, timeout=timeout)
                response.raise_for_status()
                data = response.json()
                reply = data.get("message", {}).get("content", "").strip()
                if reply:
                    return reply
                raise OllamaAgentError("Ollama returned empty response.")
            except Exception as exc:
                last_error = exc
                logger.warning("[Ollama] Attempt %d failed: %s", attempt + 1, exc)
                if attempt < retries:
                    time.sleep(0.5)

        # Mark offline in cache on failure
        _OLLAMA_CACHE["is_available"] = False
        _OLLAMA_CACHE["last_checked"] = time.time()
        raise OllamaAgentError(f"Ollama completion failed: {last_error}") from last_error


__all__ = ["OllamaAgent", "OllamaAgentConfig", "OllamaAgentError", "is_ollama_available"]
