"""Groq integration for JARVIS."""

from __future__ import annotations

import logging
import os
import time
from dataclasses import dataclass
from typing import List, Mapping, Sequence, Optional

from config import GROQ_API_KEY, GROQ_MODEL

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

    model: Optional[str] = None


class GroqAgent:
    """Thin wrapper around Groq chat completions with retry and timeout."""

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
        self.model = self._config.model or GROQ_MODEL or "llama-3.3-70b-versatile"
        self._client = Groq(api_key=GROQ_API_KEY, timeout=15.0)

    def complete(
        self,
        messages: Sequence[Mapping[str, str]],
        system_prompt: str,
        timeout: float = 15.0,
        retries: int = 1,
    ) -> str:
        """Run a chat completion with timeout (15s) and 1 retry."""
        payload: List[Mapping[str, str]] = [{"role": "system", "content": system_prompt}]
        payload.extend(messages)

        last_err = None
        for attempt in range(retries + 1):
            try:
                result = self._client.chat.completions.create(
                    model=self.model,
                    messages=list(payload),
                    temperature=0.3,
                    timeout=timeout,
                )
                if not result.choices:
                    raise GroqAgentError("Groq returned empty choices.")
                choice = result.choices[0]
                text = choice.message.content or ""
                return text.strip()
            except Exception as exc:
                last_err = exc
                logger.warning("[Groq] Attempt %d failed for model %s: %s", attempt + 1, self.model, exc)
                if attempt < retries:
                    time.sleep(0.5)

        logger.error("[Groq] All attempts failed: %s", last_err)
        raise GroqAgentError(f"Groq failed ({self.model}): {last_err}") from last_err


__all__ = ["GroqAgent", "GroqAgentConfig", "GroqAgentError"]
