"""
Learning agent: tracks patterns and improves JARVIS over time.

Fixes applied:
- Removed broken `from memory.memory_manager import ...`
- Uses memory_pkg.memory_manager (correct package path)
- Uses intent_parser.IntentResult (SINGLE schema) not brain.intent_agent.IntentResult
- Falls back gracefully if MemoryManager is unavailable
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Dict, List, Optional

logger = logging.getLogger("JARVIS.LearningAgent")

# Import the UNIFIED IntentResult from intent_parser (single source of truth)
from intent_parser import IntentResult
from .message_bus import Message, MessageBus

# Lazy import of MemoryManager — avoids circular import issues
_MemoryManager = None

def _get_memory_manager():
    global _MemoryManager
    if _MemoryManager is None:
        try:
            from memory_pkg.memory_manager import MemoryManager
            _MemoryManager = MemoryManager
        except Exception as e:
            logger.warning("[LearningAgent] MemoryManager unavailable: %s", e)
    return _MemoryManager


@dataclass
class HabitObservation:
    """Single observation derived from a user utterance/intent."""
    habit_id: str
    description: str
    count: int
    last_utterance: str


@dataclass
class AutomationSuggestion:
    """Represents an automation that JARVIS can propose to the user."""
    habit_id: str
    description: str
    times_observed: int
    suggestion_text: str


class LearningAgent:
    """Tracks repeated commands and suggests automations over time."""

    def __init__(self, memory=None) -> None:
        """
        memory: optional MemoryManager instance.
                If None, will try to create one lazily.
        """
        self._memory = memory
        self._in_memory_habits: Dict[str, dict] = {}  # fallback in-RAM tracking

    def _get_memory(self):
        """Get or lazily initialise MemoryManager."""
        if self._memory is not None:
            return self._memory
        cls = _get_memory_manager()
        if cls:
            try:
                self._memory = cls()
            except Exception as e:
                logger.debug("[LearningAgent] MemoryManager init failed: %s", e)
        return self._memory

    # ── utilities ─────────────────────────────────────────────────────────────

    @staticmethod
    def _habit_id_for_intent(intent: IntentResult) -> str:
        """Generate a stable habit ID from a parsed intent."""
        # Use intent + first target (if any) as the key
        target = (intent.targets[0] if intent.targets else "general").lower()
        return f"intent::{intent.intent}::{target}"

    # ── main surface ──────────────────────────────────────────────────────────

    def observe_turn(
        self,
        bus: MessageBus,
        intent: IntentResult,
    ) -> Optional[HabitObservation]:
        """
        Observe the latest user turn and update habit memory.
        Returns a HabitObservation or None if nothing was recorded.
        """
        last_user = bus.last(role="user")
        if last_user is None:
            return None

        utterance = last_user.content
        if not utterance.strip():
            return None

        habit_id    = self._habit_id_for_intent(intent)
        description = (
            f"User often issues intent '{intent.intent}'"
            + (f" on target '{intent.targets[0]}'" if intent.targets else "")
        )

        # ── Try persistent MemoryManager ──────────────────────────────────────
        mem = self._get_memory()
        if mem:
            try:
                mem.observe_habit(
                    habit_id=habit_id,
                    description=description,
                    metadata={
                        "last_utterance": utterance,
                        "intent": intent.intent,
                        "targets": intent.targets,
                    },
                )
                habits = {h.id: h for h in mem.get_habits()}
                entry  = habits.get(habit_id)
                count  = entry.evidence_count if entry else 1
            except Exception as e:
                logger.debug("[LearningAgent] Persistent habit update failed: %s", e)
                count = self._in_memory_track(habit_id, description, utterance)
        else:
            count = self._in_memory_track(habit_id, description, utterance)

        return HabitObservation(
            habit_id=habit_id,
            description=description,
            count=count,
            last_utterance=utterance,
        )

    def _in_memory_track(self, habit_id: str, description: str, utterance: str) -> int:
        """Fallback in-RAM habit tracking when MemoryManager is unavailable."""
        if habit_id not in self._in_memory_habits:
            self._in_memory_habits[habit_id] = {"count": 0, "description": description}
        self._in_memory_habits[habit_id]["count"] += 1
        self._in_memory_habits[habit_id]["last_utterance"] = utterance
        return self._in_memory_habits[habit_id]["count"]

    def suggest_automations(self) -> List[AutomationSuggestion]:
        """Return automation suggestions for habits seen 3+ times."""
        suggestions: List[AutomationSuggestion] = []

        # From persistent store
        mem = self._get_memory()
        if mem:
            try:
                for habit in mem.get_habits():
                    if habit.evidence_count >= 3:
                        suggestions.append(AutomationSuggestion(
                            habit_id=habit.id,
                            description=habit.description,
                            times_observed=habit.evidence_count,
                            suggestion_text=(
                                f"I've noticed you often: {habit.description} "
                                "— shall I automate this?"
                            ),
                        ))
                return suggestions
            except Exception:
                pass

        # From in-memory fallback
        for habit_id, data in self._in_memory_habits.items():
            if data["count"] >= 3:
                suggestions.append(AutomationSuggestion(
                    habit_id=habit_id,
                    description=data["description"],
                    times_observed=data["count"],
                    suggestion_text=(
                        f"I've noticed you often: {data['description']} "
                        "— shall I automate this?"
                    ),
                ))
        return suggestions

    # ── intent refinement ─────────────────────────────────────────────────────

    def refine_intent_with_habits(self, intent: IntentResult) -> IntentResult:
        """
        Optionally annotate the intent based on known habits.
        Returns the same object (or enriched copy) — never changes intent type.
        """
        habit_id = self._habit_id_for_intent(intent)

        mem = self._get_memory()
        if mem:
            try:
                habits = {h.id: h for h in mem.get_habits()}
                habit  = habits.get(habit_id)
                if habit and habit.evidence_count >= 3:
                    # Attach habit context as extra metadata (non-breaking)
                    new_extra = dict(intent.extra)
                    new_extra["habit_reinforced"]    = True
                    new_extra["habit_evidence_count"] = habit.evidence_count
                    return IntentResult(
                        intent=intent.intent,
                        targets=intent.targets,
                        query=intent.query,
                        raw=intent.raw,
                        confidence=intent.confidence,
                        extra=new_extra,
                    )
            except Exception:
                pass

        # Check in-memory fallback
        data = self._in_memory_habits.get(habit_id)
        if data and data["count"] >= 3:
            new_extra = dict(intent.extra)
            new_extra["habit_reinforced"]    = True
            new_extra["habit_evidence_count"] = data["count"]
            return IntentResult(
                intent=intent.intent,
                targets=intent.targets,
                query=intent.query,
                raw=intent.raw,
                confidence=intent.confidence,
                extra=new_extra,
            )

        return intent


__all__ = ["LearningAgent", "HabitObservation", "AutomationSuggestion"]
