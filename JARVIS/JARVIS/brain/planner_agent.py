"""Planner agent: breaks complex tasks into ordered steps."""

from __future__ import annotations

from dataclasses import dataclass
from typing import List

from .groq_agent import GroqAgent
from .intent_agent import IntentResult
from .message_bus import MessageBus


PLANNER_SYSTEM_PROMPT = """You are the Planner Agent for JARVIS.

Given a high-level intent and utterance, produce a small ordered list of
natural-language steps that JARVIS should follow to satisfy the request.

Return a JSON object with this schema and NOTHING else:
{
  "steps": [
    {"id": "step1", "description": "..."},
    {"id": "step2", "description": "..."}
  ]
}
"""


@dataclass
class PlanStep:
    id: str
    description: str


@dataclass
class Plan:
    steps: List[PlanStep]

    def is_trivial(self) -> bool:
        return len(self.steps) <= 1


class PlannerAgent:
    """LLM-backed planner that turns intents into steps."""

    def __init__(self, groq_agent: GroqAgent) -> None:
        self._groq = groq_agent

    def make_plan(self, bus: MessageBus, intent: IntentResult) -> Plan:
        """Generate a simple ordered list of steps."""
        import json

        prompt = json.dumps(
            {
                "intent": intent.intent,
                "utterance": intent.utterance,
                "target_domain": intent.target_domain,
                "parameters": intent.parameters,
            }
        )

        raw = self._groq.complete(
            messages=[{"role": "user", "content": prompt}],
            system_prompt=PLANNER_SYSTEM_PROMPT,
        )

        try:
            data = json.loads(raw)
        except Exception:  # noqa: BLE001
            # Fallback: single generic step.
            return Plan(steps=[PlanStep(id="step1", description="Respond helpfully to the user.")])

        steps_data = data.get("steps") or []
        steps: List[PlanStep] = []
        for idx, s in enumerate(steps_data, start=1):
            sid = str(s.get("id") or f"step{idx}")
            desc = str(s.get("description") or "").strip()
            if not desc:
                continue
            steps.append(PlanStep(id=sid, description=desc))

        if not steps:
            steps = [PlanStep(id="step1", description="Respond helpfully to the user.")]

        return Plan(steps=steps)


__all__ = ["PlannerAgent", "Plan", "PlanStep"]
