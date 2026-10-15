"""
JARVIS Offline Brain — Ollama LLM Agent
Connects to local Ollama server. Fully OFFLINE - no internet required.
"""
import logging
import requests
from dataclasses import dataclass
from typing import List, Mapping, Sequence, Optional

logger = logging.getLogger(__name__)

# ── Auto-detect which model is installed ─────────────────────────────────────
def _get_best_model() -> str:
    """Query Ollama and return the best available model name."""
    try:
        r = requests.get("http://localhost:11434/api/tags", timeout=1.5)
        models = r.json().get("models", [])
        if not models:
            return "llama3.2:3b"
        # Prefer faster models for low latency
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
        # Auto-detect model if not specified
        if not self._config.model:
            self._config.model = _get_best_model()
        logger.info("[Ollama] Using model: %s", self._config.model)

        # Verify Ollama is reachable
        try:
            requests.get("http://localhost:11434", timeout=1.0)
            logger.info("[Ollama] Server reachable.")
        except requests.exceptions.RequestException:
            logger.warning("[Ollama] Server NOT detected on localhost:11434. Start Ollama first!")

    def complete(
        self,
        messages: Sequence[Mapping[str, str]],
        system_prompt: str,
    ) -> str:
        """Run a local chat completion via Ollama and return the reply text."""
        payload = {
            "model": self._config.model,
            "messages": [{"role": "system", "content": system_prompt}] + list(messages),
            "stream": False,
            "options": {
                "temperature": 0.3,
                "num_predict": 200,   # Keep responses short
            }
        }

        try:
            logger.debug("[Ollama] Sending request to %s", self._config.base_url)
            response = requests.post(self._config.base_url, json=payload, timeout=12)
            response.raise_for_status()
            data = response.json()
            reply = data.get("message", {}).get("content", "").strip()
            logger.info("[Ollama] Response: %r", reply[:100])
            return reply or "I computed a response but it was empty, Sir."
        except requests.exceptions.ConnectionError:
            logger.error("[Ollama] Cannot connect. Is Ollama running?")
            return "Sir, Ollama is offline. Please run: ollama serve"
        except requests.exceptions.Timeout:
            logger.error("[Ollama] Request timed out after 12s.")
            return "Sir, the local model is taking too long. It may be busy."
        except Exception as exc:
            logger.error("[Ollama] Unexpected error: %s", exc)
            return "Sir, my language core hit an unexpected error. Check logs."


__all__ = ["OllamaAgent", "OllamaAgentConfig", "OllamaAgentError"]
