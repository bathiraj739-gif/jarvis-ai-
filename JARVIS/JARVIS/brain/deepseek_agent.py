"""DeepSeek LLM agent integration for JARVIS."""

from __future__ import annotations

import logging
import os
import time
from dataclasses import dataclass
from typing import List, Mapping, Sequence, Optional

import requests

from config import DEEPSEEK_API_KEY, DEEPSEEK_MODEL

logger = logging.getLogger(__name__)


class DeepSeekAgentError(RuntimeError):
    """Raised when DeepSeek chat completions fail."""


@dataclass
class DeepSeekAgentConfig:
    """Configuration for DeepSeek LLM agent."""

    model: Optional[str] = None
    base_url: str = "https://api.deepseek.com/chat/completions"


class DeepSeekAgent:
    """Thin wrapper for DeepSeek chat completions with timeout and retry."""

    def __init__(self, config: Optional[DeepSeekAgentConfig] = None) -> None:
        self.api_key = DEEPSEEK_API_KEY or os.getenv("DEEPSEEK_API_KEY")
        if not self.api_key:
            raise DeepSeekAgentError("DEEPSEEK_API_KEY is not set.")

        self._config = config or DeepSeekAgentConfig()
        self.model = self._config.model or DEEPSEEK_MODEL or "deepseek-chat"
        self.base_url = self._config.base_url

    def complete(
        self,
        messages: Sequence[Mapping[str, str]],
        system_prompt: str,
        timeout: float = 15.0,
        retries: int = 1,
    ) -> str:
        """Run DeepSeek chat completion with 15s timeout and 1 retry."""
        payload: List[Mapping[str, str]] = [{"role": "system", "content": system_prompt}]
        payload.extend(messages)

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        body = {
            "model": self.model,
            "messages": payload,
            "temperature": 0.3,
            "stream": False,
        }

        last_err = None
        for attempt in range(retries + 1):
            try:
                response = requests.post(
                    self.base_url,
                    json=body,
                    headers=headers,
                    timeout=timeout,
                )
                response.raise_for_status()
                data = response.json()
                choices = data.get("choices", [])
                if not choices:
                    raise DeepSeekAgentError("DeepSeek returned empty choices.")
                text = choices[0].get("message", {}).get("content", "").strip()
                if text:
                    return text
                raise DeepSeekAgentError("DeepSeek returned empty message content.")
            except Exception as exc:
                last_err = exc
                logger.warning("[DeepSeek] Attempt %d failed for model %s: %s", attempt + 1, self.model, exc)
                if attempt < retries:
                    time.sleep(0.5)

        logger.error("[DeepSeek] All attempts failed: %s", last_err)
        raise DeepSeekAgentError(f"DeepSeek failed ({self.model}): {last_err}") from last_err


__all__ = ["DeepSeekAgent", "DeepSeekAgentConfig", "DeepSeekAgentError"]
