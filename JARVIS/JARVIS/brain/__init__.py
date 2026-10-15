"""
JARVIS Multi-Agent Brain  (Phase 2 — Intelligence)
===================================================
Changes from Phase 1:
  • Brain is a real decision-maker, not a static router
  • Confidence evaluation: low-confidence intents trigger clarification
  • Missing-parameter detection: uses IntentResult.extra['needs']
  • Unified memory: Brain now uses the passed Memory object for context
    instead of a private MessageBus — single source of truth
  • MessageBus is kept ONLY as a lightweight ephemeral session log
    (not for LLM context — Memory.conversation_context() is used instead)
  • Multi-command awareness: decide() accepts a single intent;
    main.py loops over parse_multi() results
  • reason field in BrainDecision for debuggability

Pipeline (unchanged externally):
  IntentParser → BrainOrchestrator.decide(intent, user_text, memory)
              → BrainDecision → main.py routes to executor / TTS
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional, TYPE_CHECKING

import requests

logger = logging.getLogger("JARVIS.Brain")

if TYPE_CHECKING:
    from memory import Memory

# ── Internal agents ───────────────────────────────────────────────────────────
from .groq_agent import GroqAgent, GroqAgentError
from .ollama_agent import OllamaAgent, OllamaAgentConfig, OllamaAgentError
from .message_bus  import Message, MessageBus
from .learning_agent import LearningAgent

# ── Unified schema ────────────────────────────────────────────────────────────
from intent_parser import IntentResult


# ══════════════════════════════════════════════════════════════════════════════
# Decision result
# ══════════════════════════════════════════════════════════════════════════════

@dataclass
class BrainDecision:
    """
    Structured decision from BrainOrchestrator.decide().

    type:
      'action'        → execute via ActionExecutor
      'conversation'  → LLM-generated chat reply
      'clarification' → ask user for missing info before acting
      'stop'          → shutdown signal
    """
    type:       str                           # action | conversation | clarification | stop
    intent:     IntentResult
    confidence: float = 1.0
    response:   Optional[str] = None         # pre-generated text for conv / clarification
    reason:     str = ""                     # human-readable explanation for this decision
    plan_steps: List[str] = field(default_factory=list)
    metadata:   Dict[str, Any] = field(default_factory=dict)


# ══════════════════════════════════════════════════════════════════════════════
# JARVIS system prompt
# ══════════════════════════════════════════════════════════════════════════════

_JARVIS_SYSTEM = (
    "You are JARVIS, a warm and highly capable personal assistant. "
    "Sound natural, thoughtful, and human, never robotic. "
    "Speak like a smart teammate who can chat, brainstorm ideas, and give practical suggestions. "
    "Detect Tamil and English and reply in the same language. "
    "Do not say you are an AI. Keep normal answers concise, but be more expansive when the user asks for ideas or advice. "
    "Current date and time: {datetime}."
)


def _build_system_prompt() -> str:
    return _JARVIS_SYSTEM.format(
        datetime=datetime.now().strftime("%A, %B %d %Y, %I:%M %p")
    )


# ══════════════════════════════════════════════════════════════════════════════
# Clarification message templates
# ══════════════════════════════════════════════════════════════════════════════

_CLARIFY_MSGS: Dict[str, str] = {
    "contact_name":  "Who should I send that to, Sir?",
    "message_text":  "What would you like me to say?",
    "city_name":     "Which city should I check the weather for, Sir?",
    "note_text":     "What should I note down, Sir?",
    "search_query":  "What would you like me to search for?",
    "alarm_time":    "What time should I set the alarm for, Sir?",
    "generic":       "Could you be more specific, Sir? I want to make sure I do the right thing.",
}


def _clarify_for_needs(needs: List[str]) -> str:
    """Pick the best clarification message for the first missing parameter."""
    if not needs:
        return _CLARIFY_MSGS["generic"]
    return _CLARIFY_MSGS.get(needs[0], _CLARIFY_MSGS["generic"])


# ══════════════════════════════════════════════════════════════════════════════
# Brain Orchestrator
# ══════════════════════════════════════════════════════════════════════════════

class BrainOrchestrator:
    """
    Central decision layer. Thinks before acting.

      decide(intent, user_text, memory) → BrainDecision
    """

    # ── Intent classification ──────────────────────────────────────────────────
    ACTION_INTENTS = {
        "open_app", "open_url", "close_browser",
        "search_web", "youtube_play", "youtube_search",
        "get_time", "get_date", "get_weather", "get_news",
        "volume_up", "volume_down", "mute",
        "take_screenshot", "lock_screen",
        "scroll_up", "scroll_down",
        "type_text", "click", "notepad_write", "type_chatgpt",
        "system_status", "system_info",
        "set_alarm", "list_alarms", "open_folder",
        "shutdown_pc", "restart_pc",
        "send_message", "send_whatsapp", "send_telegram", "make_call",
        "switch_personality", "look_check",
        "create_note", "read_notes",
        "xampp_start_apache", "xampp_stop_apache", "xampp_start_mysql",
    }

    # Intents that always require confirmation before execution (safety)
    CONFIRM_INTENTS = {"shutdown_pc", "restart_pc"}

    STOP_INTENTS = {"stop"}

    # Confidence below this → route to conversation / clarification instead of action
    # NOTE: LLM-matched intents come back with 0.6+, so threshold must be < 0.6
    CONFIDENCE_THRESHOLD = 0.50

    def __init__(self) -> None:
        # Session-level ephemeral log (not used for LLM context — Memory is)
        self.bus             = MessageBus()
        self.learning_agent  = LearningAgent()
        self._llm: Optional[Any] = None
        self._llm_init_attempted = False

        # Clarification state: if we asked a clarification question,
        # store the pending partial intent so next user reply fills it in.
        self._pending_clarification: Optional[IntentResult] = None

    # ── LLM lazy init ────────────────────────────────────────────────────────

    def _ollama_available(self) -> bool:
        try:
            response = requests.get(
                OllamaAgentConfig().base_url.replace("/api/chat", "/api/tags"),
                timeout=2,
            )
            response.raise_for_status()
            return True
        except Exception:
            return False

    def _get_llm(self) -> Optional[Any]:
        if self._llm is None and not self._llm_init_attempted:
            self._llm_init_attempted = True
            if self._ollama_available():
                try:
                    self._llm = OllamaAgent()
                    logger.info("[Brain] Ollama LLM agent initialised.")
                    return self._llm
                except OllamaAgentError as e:
                    logger.warning("[Brain] Ollama unavailable: %s", e)
                except Exception as e:
                    logger.warning("[Brain] Ollama init failed: %s", e)

            try:
                self._llm = GroqAgent()
                logger.info("[Brain] Groq LLM agent initialised as fallback.")
            except GroqAgentError as e:
                logger.warning("[Brain] Groq unavailable: %s", e)
            except Exception as e:
                logger.warning("[Brain] Groq init failed: %s", e)
        return self._llm

    # ── Main decision entry point ──────────────────────────────────────────────

    def decide(
        self,
        intent: IntentResult,
        user_text: str,
        memory: Optional["Memory"] = None,
    ) -> BrainDecision:
        """
        Core decision logic.

        1. If we were waiting for a clarification answer, resolve it.
        2. Check for STOP.
        3. Evaluate confidence — low → clarify or forward to LLM.
        4. Check for missing parameters ('needs') → clarification.
        5. Confirm destructive intents (shutdown/restart).
        6. Route action or conversation.
        """

        # ── Post to ephemeral session log ─────────────────────────────────────
        self.bus.post(Message(
            role="user",
            content=user_text,
            sender="user",
            metadata={"intent": intent.intent},
        ))

        # ── 1. Resolve pending clarification ──────────────────────────────────
        if self._pending_clarification is not None:
            resolved = self._resolve_clarification(intent, user_text)
            if resolved is not None:
                intent = resolved
            self._pending_clarification = None

        # ── 2. STOP ───────────────────────────────────────────────────────────
        if intent.intent in self.STOP_INTENTS:
            return BrainDecision(
                type="stop",
                intent=intent,
                confidence=1.0,
                reason="User requested shutdown.",
            )

        # ── 3. Confidence check ───────────────────────────────────────────────
        if intent.confidence < self.CONFIDENCE_THRESHOLD:
            # Too uncertain — ask LLM for a better response
            logger.info("[Brain] Low confidence (%.2f) — routing to conversation.",
                        intent.confidence)
            response = self._generate_llm_response(user_text, memory)
            self._post_assistant(response)
            return BrainDecision(
                type="conversation",
                intent=intent,
                confidence=intent.confidence,
                response=response,
                reason=f"Confidence {intent.confidence:.2f} below threshold {self.CONFIDENCE_THRESHOLD}.",
            )

        # ── 4. Missing parameters → clarification ─────────────────────────────
        needs = intent.extra.get("needs", [])
        if needs:
            clarify_msg = _clarify_for_needs(needs)
            # Store partial intent for next turn
            self._pending_clarification = intent
            logger.info("[Brain] Clarification needed: %s", needs)
            return BrainDecision(
                type="clarification",
                intent=intent,
                confidence=intent.confidence,
                response=clarify_msg,
                reason=f"Missing required parameters: {needs}",
            )

        # ── 5. Destructive intent confirmation ────────────────────────────────
        if intent.intent in self.CONFIRM_INTENTS:
            confirm_msg = (
                f"Are you sure you want me to {intent.intent.replace('_', ' ')}, Sir? "
                "Say 'yes confirm' to proceed."
            )
            self._pending_clarification = intent
            return BrainDecision(
                type="clarification",
                intent=intent,
                confidence=intent.confidence,
                response=confirm_msg,
                reason="Destructive intent requires confirmation.",
            )

        # ── 6a. Known action ──────────────────────────────────────────────────
        if intent.intent in self.ACTION_INTENTS:
            refined = self.learning_agent.refine_intent_with_habits(intent)
            self.learning_agent.observe_turn(self.bus, refined)
            return BrainDecision(
                type="action",
                intent=refined,
                confidence=refined.confidence,
                reason=f"Matched known action: {refined.intent}",
                plan_steps=[f"Execute: {refined.intent}"],
            )

        # ── 6b. Conversation / LLM fallback ──────────────────────────────────
        response = self._generate_llm_response(user_text, memory)
        self._post_assistant(response)
        self.learning_agent.observe_turn(self.bus, intent)
        return BrainDecision(
            type="conversation",
            intent=intent,
            confidence=0.8,
            response=response,
            reason="No matching action — LLM conversation.",
        )

    # ── Clarification resolution ───────────────────────────────────────────────

    def _resolve_clarification(
        self, new_intent: IntentResult, user_text: str
    ) -> Optional[IntentResult]:
        """
        Try to fill in missing parameters from the user's follow-up answer.
        Returns the updated intent, or None to discard and reparse.
        """
        pending = self._pending_clarification
        if pending is None:
            return None

        needs = list(pending.extra.get("needs", []))

        # Shutdown/restart confirmation
        if pending.intent in self.CONFIRM_INTENTS:
            if any(x in user_text.lower() for x in ["yes", "confirm", "proceed", "do it"]):
                # Remove confirmation requirement — proceed
                new_extra = dict(pending.extra)
                new_extra.pop("needs", None)
                return IntentResult(
                    intent=pending.intent,
                    targets=pending.targets,
                    query=pending.query,
                    raw=user_text,
                    confidence=1.0,
                    extra=new_extra,
                )
            else:
                return None  # Treat as fresh command

        # Missing contact_name → use the follow-up utterance as the name
        if "contact_name" in needs:
            needs.remove("contact_name")
            name = user_text.strip().split(".")[0]  # take first sentence
            targets = pending.targets or []
            if not targets:
                targets = [name]
            new_extra = dict(pending.extra)
            new_extra["needs"] = needs
            return IntentResult(
                intent=pending.intent,
                targets=targets,
                query=pending.query,
                raw=user_text,
                confidence=pending.confidence,
                extra=new_extra,
            )

        # Missing message_text → use follow-up as message
        if "message_text" in needs:
            needs.remove("message_text")
            new_extra = dict(pending.extra)
            new_extra["needs"] = needs
            return IntentResult(
                intent=pending.intent,
                targets=pending.targets,
                query=user_text.strip(),
                raw=user_text,
                confidence=pending.confidence,
                extra=new_extra,
            )

        # Missing city_name → use follow-up as city
        if "city_name" in needs:
            needs.remove("city_name")
            new_extra = dict(pending.extra)
            new_extra["needs"] = needs
            return IntentResult(
                intent=pending.intent,
                targets=[user_text.strip()],
                query=pending.query,
                raw=user_text,
                confidence=pending.confidence,
                extra=new_extra,
            )

        # Missing note_text → use follow-up as the note body
        if "note_text" in needs:
            needs.remove("note_text")
            new_extra = dict(pending.extra)
            new_extra["needs"] = needs
            return IntentResult(
                intent=pending.intent,
                targets=pending.targets,
                query=user_text.strip(),
                raw=user_text,
                confidence=pending.confidence,
                extra=new_extra,
            )

        # Still needs something but we don't know how to fill it — discard
        return None

    # ── LLM conversation ──────────────────────────────────────────────────────

    def _generate_llm_response(
        self, user_text: str, memory: Optional["Memory"] = None
    ) -> str:
        """
        Generate a conversational reply via local Ollama.
        Uses Memory.conversation_context() as the unified history source.
        """
        llm = self._get_llm()
        if llm is None:
            return (
                "I'm not connected to my neural core right now, Sir. "
                "Please ensure Ollama is running locally."
            )

        # Build conversation history from Memory (the single source of truth)
        history: List[Dict] = []
        if memory is not None:
            history = memory.conversation_context(n=10)
        else:
            # Fallback to session bus if memory unavailable
            for msg in self.bus.history[-16:]:
                if msg.role in ("user", "assistant"):
                    history.append({"role": msg.role, "content": msg.content})

        # Ensure current turn is in history
        if not history or history[-1].get("content") != user_text:
            history.append({"role": "user", "content": user_text})

        try:
            response = llm.complete(
                messages=history,
                system_prompt=_build_system_prompt(),
            )
            if (
                isinstance(llm, OllamaAgent)
                and any(
                    phrase in response.lower()
                    for phrase in (
                        "ollama is offline",
                        "taking too long",
                        "unexpected error",
                    )
                )
            ):
                try:
                    groq = GroqAgent()
                    logger.info("[Brain] Falling back to Groq after slow/unavailable Ollama response.")
                    return groq.complete(
                        messages=history,
                        system_prompt=_build_system_prompt(),
                    )
                except (GroqAgentError, Exception) as exc:
                    logger.warning("[Brain] Groq fallback after Ollama failure also failed: %s", exc)
            return response
        except (OllamaAgentError, GroqAgentError) as e:
            logger.error("[Brain] LLM response failed: %s", e)
            return "My language module hit a snag, Sir. Give me a moment."
        except Exception as e:
            logger.error("[Brain] Unexpected LLM error: %s", e)
            return "Something went sideways on my end, Sir. Let me regroup."

    def _post_assistant(self, text: str) -> None:
        self.bus.post(Message(role="assistant", content=text, sender="brain"))

    # ── Props the main loop uses ──────────────────────────────────────────────

    @property
    def waiting_for_clarification(self) -> bool:
        return self._pending_clarification is not None

    # ── API-compatible wrappers (FastAPI server) ──────────────────────────────

    async def process_command(self, command: str, user_id: str = None,
                              context: dict = None) -> dict:
        try:
            from intent_parser import IntentParser
            parser = IntentParser()
            intent = parser.parse(command)
            decision = self.decide(intent, command)
            return {
                "success": True,
                "type": decision.type,
                "response": decision.response or f"Executing: {intent.intent}",
                "intent": intent.intent,
                "confidence": decision.confidence,
                "reason": decision.reason,
            }
        except Exception as e:
            logger.error("[Brain] process_command failed: %s", e)
            return {"success": False, "response": f"Brain error: {e}", "error": str(e)}

    async def get_health_status(self) -> dict:
        llm_ok = self._get_llm() is not None
        return {
            "status": "healthy",
            "agents": {
                "ollama":   "ok" if llm_ok else "offline",
                "learning": "ok",
                "bus":      "ok",
            },
        }

    async def get_command_history(self, limit: int = 50, user_id: str = None) -> list:
        return [
            {
                "role": msg.role,
                "content": msg.content,
                "timestamp": msg.created_at.isoformat(),
            }
            for msg in self.bus.history[-limit:]
        ]

    async def initialize(self) -> None:
        pass

    async def cleanup(self) -> None:
        pass


__all__ = ["BrainOrchestrator", "BrainDecision"]
