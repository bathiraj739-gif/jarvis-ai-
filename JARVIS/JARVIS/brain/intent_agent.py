"""Intent agent: understands exactly what the user wants.

This first version relies on the Groq LLM to classify user input into a small
set of structured intents that downstream agents can reason about.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict

from .groq_agent import GroqAgent
from .message_bus import Message, MessageBus


INTENT_SYSTEM_PROMPT = """You are the Intent Agent for JARVIS, an autonomous AI assistant.

Your ONLY job is to convert the latest user utterance into a small JSON object
describing what they want.

Respond with STRICT JSON ONLY. No prose, no markdown.

Schema:
{
  "intent": "<one of: small_talk, ask_question, run_tool, manage_memory, control_device, unknown>",
  "utterance": "<the raw user text>",
  "target_domain": "<optional high-level domain like 'smart_home', 'system', 'search', or 'general'>",
  "parameters": { "key": "value", ... }
}
"""


@dataclass
class IntentResult:
    intent: str
    utterance: str
    target_domain: str
    parameters: Dict[str, Any]


class IntentAgent:
    """LLM-backed intent classifier."""

    def __init__(self, groq_agent: GroqAgent) -> None:
        self._groq = groq_agent

    def infer_intent(self, bus: MessageBus) -> IntentResult:
        """Use the last user message on the bus to infer intent."""
        last_user = bus.last(role="user")
        if last_user is None:
            return IntentResult(
                intent="unknown",
                utterance="",
                target_domain="general",
                parameters={},
            )

        raw = self._groq.complete(
            messages=[{"role": "user", "content": last_user.content}],
            system_prompt=INTENT_SYSTEM_PROMPT,
        )

        data: Dict[str, Any]
        try:
            import json

            data = json.loads(raw)
        except Exception:  # noqa: BLE001
            # Fall back to a generic shape if parsing fails.
            data = {
                "intent": "unknown",
                "utterance": last_user.content,
                "target_domain": "general",
                "parameters": {},
            }

        return IntentResult(
            intent=str(data.get("intent", "unknown")),
            utterance=str(data.get("utterance", last_user.content)),
            target_domain=str(data.get("target_domain", "general")),
            parameters=dict(data.get("parameters", {})),
        )


__all__ = ["IntentAgent", "IntentResult"]
