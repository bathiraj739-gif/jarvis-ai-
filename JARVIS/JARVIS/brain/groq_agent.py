"""Groq LLaMA 3.3 70B integration for JARVIS."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import List, Mapping, Sequence

from config import GROQ_API_KEY

logger = logging.getLogger(__name__)

try:
    from groq import Groq  # type: ignore
    from groq import RateLimitError
except Exception:  # noqa: BLE001
    Groq = None  # type: ignore[assignment,misc]
    RateLimitError = None  # type: ignore[assignment,misc]


class GroqAgentError(RuntimeError):
    """Raised when Groq chat completions fail."""


@dataclass
class GroqAgentConfig:
    """Configuration for the Groq LLM agent."""

    model: str = "llama-3.1-8b-instant"


class GroqAgent:
    """Thin wrapper around Groq chat completions."""

    def __init__(self, config: GroqAgentConfig | None = None) -> None:
        if Groq is None:
            raise GroqAgentError(
                "groq Python client is required. Install with `pip install groq`."
            )
        if not GROQ_API_KEY:
            raise GroqAgentError(
                "GROQ_API_KEY is not set. Add it to your .env before using the brain."
            )

        self._config = config or GroqAgentConfig()
        self._client = Groq(api_key=GROQ_API_KEY)

    def complete(
        self,
        messages: Sequence[Mapping[str, str]],
        system_prompt: str,
    ) -> str:
        """Run a chat completion and return the assistant text."""
        payload: List[Mapping[str, str]] = [{"role": "system", "content": system_prompt}]
        payload.extend(messages)

        try:
            result = self._client.chat.completions.create(  # type: ignore[call-arg]
                model=self._config.model,
                messages=list(payload),
                temperature=0.3,
            )
        except RateLimitError as exc:
            logger.error("Groq rate limit exceeded: %s", exc)
            # Return fallback response instead of crashing
            return "Bro, my brain API hit its limit for now. Try again after a few minutes."
        except Exception as exc:  # noqa: BLE001
            logger.exception("Groq chat completion failed: %s", exc)
            raise GroqAgentError(f"Groq chat completion failed: {exc}") from exc

        choice = result.choices[0]
        text = choice.message.content or ""
        return text.strip()


__all__ = ["GroqAgent", "GroqAgentConfig", "GroqAgentError"]
