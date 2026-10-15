import logging
import sys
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
        if not text.strip():
            return {"status": "error", "error": "Empty input string."}

        self._ensure_user_exists(user_id, db)

        intents = self.parser.parse_multi(text)
        final_responses = []
        last_intent = "llm_chat"
        min_conf = 1.0
        should_stop = False

        self.memory.add_turn("user", text)

        for intent in intents:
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
                    result = self.executor.execute(decision.intent)
                    response = result if result != "__STOP__" else "Stopping execution."
                    if result == "__STOP__":
                        should_stop = True
                except Exception as exc:
                    logger.error("[Backend] Executor failed: %s", exc)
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
