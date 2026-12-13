import logging
import sys
import time
from pathlib import Path

from sqlalchemy.orm import Session

root_dir = Path(__file__).resolve().parent.parent.parent
if str(root_dir) not in sys.path:
    sys.path.insert(0, str(root_dir))

from action_executor import ActionExecutor
from brain import BrainOrchestrator
from device_manager import DeviceManager
from intent_parser import IntentParser
from memory import get_memory
from personality import PersonalityEngine
from scheduler import Scheduler
from stt_engine import STTConfig, STTEngine
from backend.database.models import Conversation, User


logger = logging.getLogger("Backend.JarvisService")
logging.basicConfig(level=logging.INFO)


class JarvisService:
    def __init__(self):
        logger.info("[Backend] Starting JARVIS Intelligence Service Core...")
        self.memory = get_memory()
        self.dm = DeviceManager()
        self.dm.connect_all()
        self.brain = BrainOrchestrator()
        self.personality = PersonalityEngine(
            mode=self.memory.preference("personality_mode", "companion"),
            owner="Dhayalan",
        )
        self.parser = IntentParser()
        self.scheduler = Scheduler(
            speak_fn=lambda text: logger.info("[Scheduler] %s", text),
            poll_interval=20.0,
        )
        self.scheduler.start()

        def llm_fn(text: str) -> str:
            from intent_parser import IntentResult

            dummy = IntentResult(intent="llm_chat", raw=text, confidence=0.5)
            decision = self.brain.decide(dummy, text, memory=self.memory)
            return decision.response or "I have no response right now."

        self.executor = ActionExecutor(
            device_manager=self.dm,
            memory=self.memory,
            llm_fn=llm_fn,
            scheduler=self.scheduler,
            personality=self.personality,
        )
        self.scheduler.set_executor(self.executor)
        try:
            self.scheduler.load_routines_from_db(self.memory)
        except Exception as exc:
            logger.warning("[Backend] Failed to load saved routines: %s", exc)

        try:
            self.stt = STTEngine(cfg=STTConfig(use_local=True))
            logger.info("[Backend] STT engine initialised.")
        except Exception as exc:
            self.stt = None
            logger.warning("[Backend] STT unavailable. Voice endpoint will stay disabled: %s", exc)

        logger.info("[Backend] JARVIS pipeline connected.")

    def _ensure_user_exists(self, user_id: str, db: Session):
        try:
            user = db.query(User).filter(User.user_id == user_id).first()
            if not user:
                logger.info("[DB] Creating new user: %s", user_id)
                new_user = User(user_id=user_id)
                db.add(new_user)
                db.commit()
                db.refresh(new_user)
            else:
                logger.info("[DB] User already exists: %s", user_id)
        except Exception as exc:
            db.rollback()
            logger.error("[DB ERROR] User registration error: %s", exc)
            raise

    def process_input(self, text: str, user_id: str, db: Session) -> dict:
        import json

        # Stage a: raw text received at /api/v1/chat
        logger.info("[Chat Stage a] Raw text received at /api/v1/chat: %r (user_id: %s)", text, user_id)

        if not text.strip():
            return {"status": "error", "error": "Empty input string."}

        self._ensure_user_exists(user_id, db)

        # Check command router for direct desktop execution intents
        try:
            from backend.automation import get_command_router, get_execution_service, CommandIntent
            router = get_command_router()
            parsed = router.route(text)
            if parsed.intent in (
                CommandIntent.OPEN_APPLICATION,
                CommandIntent.OPEN_WEBSITE,
                CommandIntent.CALCULATE,
                CommandIntent.SYSTEM_COMMAND,
            ):
                logger.info("[Chat Router] Dispatching to ExecutionService: %s (action: %s, target: %s)",
                            parsed.intent.value, parsed.action, parsed.target)
                exec_service = get_execution_service()
                exec_res = exec_service.execute_command(text, user_id=user_id)
                final_text = exec_res.get("spoken_response") or exec_res.get("message")

                self.memory.add_turn("user", text)
                self.memory.add_turn("assistant", final_text)
                self.memory.log(parsed.intent.value, text, final_text, success=exec_res.get("success", False))

                try:
                    conv = Conversation(
                        user_id=user_id,
                        message=text,
                        response=final_text,
                        intent=parsed.intent.value,
                        confidence=1.0 if exec_res.get("success") else 0.5,
                    )
                    db.add(conv)
                    db.commit()
                    db.refresh(conv)
                except Exception as db_exc:
                    db.rollback()
                    logger.error("[DB ERROR] Conversation insertion failed: %s", db_exc)

                return {
                    "status": "success" if exec_res.get("success") else "error",
                    "response": final_text,
                    "message": final_text,
                    "intent": parsed.intent.value,
                    "confidence": 1.0 if exec_res.get("success") else 0.5,
                    "action": exec_res.get("action"),
                    "target": exec_res.get("target"),
                    "success": exec_res.get("success"),
                }
        except Exception as router_err:
            logger.warning("[Chat Router] Fast route failed, falling back to multi-parse: %s", router_err)

        intents = self.parser.parse_multi(text)

        # Stage b: intent parser output (the parsed steps as JSON)
        intents_json = [
            {
                "intent": i.intent,
                "targets": i.targets,
                "query": i.query,
                "confidence": i.confidence,
                "raw": i.raw,
                "extra": i.extra,
            }
            for i in intents
        ]
        logger.info("[Chat Stage b] Intent parser output (steps as JSON): %s", json.dumps(intents_json, indent=2))

        final_responses = []
        last_intent = "llm_chat"
        min_conf = 1.0
        should_stop = False

        self.memory.add_turn("user", text)

        for idx, intent in enumerate(intents):
            last_intent = intent.intent
            min_conf = min(min_conf, intent.confidence)

            decision = self.brain.decide(intent, text, memory=self.memory)
            response = ""
            if decision.type == "stop":
                response = "Shutting down the backend service..."
                should_stop = True
            elif decision.type == "conversation":
                response = decision.response or "Understood."
            elif decision.type == "action":
                try:
                    # Stage c is logged right inside ActionExecutor.execute / _dispatch
                    logger.info("[Chat Stage c] Action step scheduled for intent: %s (targets: %s, query: %r)",
                                intent.intent, intent.targets, intent.query)
                    result = self.executor.execute(decision.intent)
                    # Stage d is logged right inside ActionExecutor.execute
                    logger.info("[Chat Stage d] Action step executed. Result: %r", result)
                    response = result if result != "__STOP__" else "Stopping execution."
                    if result == "__STOP__":
                        should_stop = True

                    # Multi-step requirement: wait 1.5s after launching Chrome before next step
                    if len(intents) > 1 and idx < len(intents) - 1:
                        is_chrome = any("chrome" in str(tgt).lower() for tgt in (intent.targets or []))
                        if intent.intent in ("open_app", "open_url") or is_chrome:
                            logger.info("[Multi-step] Waiting 1.5s after step '%s' before proceeding...", intent.intent)
                            time.sleep(1.5)
                except Exception as exc:
                    logger.error("[Chat Stage d] Action step execution failed: %s", exc, exc_info=True)
                    response = f"Error executing {intent.intent}: {exc}"
            elif decision.type == "clarification":
                response = decision.response or "Could you be more specific?"

            if self.personality:
                response = self.personality.wrap(response)

            self.memory.add_turn("assistant", response)
            self.memory.log(intent.intent, text, response, success=True)
            final_responses.append(response)

            if should_stop or decision.type == "clarification":
                break

        final_text = " ".join(final_responses).strip()

        logger.info("[DB] Attempting to insert conversation for user %s", user_id)
        try:
            conv = Conversation(
                user_id=user_id,
                message=text,
                response=final_text,
                intent=last_intent,
                confidence=min_conf,
            )
            db.add(conv)
            db.commit()
            db.refresh(conv)
            logger.info("[DB] Conversation inserted successfully (ID: %s)", conv.id)
        except Exception as exc:
            db.rollback()
            logger.error("[DB ERROR] Conversation insertion failed: %s", exc)
            raise

        return {
            "status": "success",
            "response": final_text,
            "message": final_text,
            "intent": last_intent,
            "confidence": min_conf,
        }

    def process_voice(self, audio_bytes: bytes, user_id: str, db: Session) -> dict:
        if self.stt is None:
            return {
                "status": "error",
                "error": "Speech-to-text is not available on this backend yet.",
            }

        try:
            stt_result = self.stt.transcribe(audio_bytes)
            text = stt_result.text
            if not text or len(text) < 2:
                return {"status": "error", "error": "Audio indiscernible or empty"}

            logger.info("[Backend] Voice extracted: %r", text)
            result = self.process_input(text, user_id, db)
            result["text_transcribed"] = text
            return result
        except Exception as exc:
            logger.error("[Backend] Audio pipeline crash: %s", exc)
            return {"status": "error", "error": str(exc)}

    def get_greeting(self) -> str:
        import datetime

        hour = datetime.datetime.now().hour
        return self.personality.greet(hour) if self.personality else "Hello."


jarvis_core = JarvisService()
