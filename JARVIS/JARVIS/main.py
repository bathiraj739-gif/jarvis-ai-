"""
JARVIS — Production Main Entry Point
======================================
Pipeline:
  Voice Input -> STT -> IntentParser -> BrainOrchestrator.decide()
     -> ActionExecutor (if action)
     -> PersonalityEngine.wrap() (response styling)
     -> TTS speak
     -> Memory.store()
     -> repeat

Fallback: if microphone unavailable, falls back to text input mode.

Author: JARVIS Core
"""

from __future__ import annotations

import datetime
import logging
import os
import sys
import time
import traceback
from pathlib import Path

from dotenv import load_dotenv
load_dotenv()

# ── Logging ──────────────────────────────────────────────────────────────────
LOG_DIR = Path(__file__).parent / "logs"
LOG_DIR.mkdir(exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.FileHandler(LOG_DIR / "jarvis_run.log", encoding="utf-8"),
        logging.StreamHandler(sys.stdout),
    ],
)
logger = logging.getLogger("JARVIS.Main")

# Suppress noisy third-party loggers
for _lib in ("httpx", "httpcore", "groq", "openai", "urllib3", "pyttsx3"):
    logging.getLogger(_lib).setLevel(logging.WARNING)

OWNER = "Dhayalan"

# ══════════════════════════════════════════════════════════════════════════════
# BANNER
# ══════════════════════════════════════════════════════════════════════════════

def _banner() -> None:
    print("\n" + "=" * 62)
    print("     J A R V I S   —   Personal AI System")
    print(f"     Owner: {OWNER}   |   " +
          datetime.datetime.now().strftime("%A, %d %B %Y %I:%M %p"))
    print("=" * 62 + "\n")


# ══════════════════════════════════════════════════════════════════════════════
# STT CORRECTION TABLE
# ══════════════════════════════════════════════════════════════════════════════

_STT_FIXES = {
    "javas":     "jarvis",
    "jarves":    "jarvis",
    "travis":    "jarvis",
    "service":   "jarvis",
    "yutube":    "youtube",
    "you tube":  "youtube",
    "note pad":  "notepad",
    "what sup":  "whatsapp",
}

_VOICE_NOISE_SET = {
    "thank you", "thanks", ".", " ", "bye bye", "hmm", "you", "okay", "ok",
}

def _fix_stt(text: str) -> str:
    t = text.lower().strip()
    for wrong, right in _STT_FIXES.items():
        t = t.replace(wrong, right)
    return t


# ══════════════════════════════════════════════════════════════════════════════
# COMPONENT BOOT HELPERS
# ══════════════════════════════════════════════════════════════════════════════

def _try(label: str, fn):
    """
    Run fn(), print pass/fail, return result or None on failure.
    Never crashes the boot sequence.
    """
    print(f"  [{label}] ...", end=" ", flush=True)
    try:
        result = fn()
        print("OK")
        return result
    except Exception as exc:
        print(f"FAIL  ({exc})")
        logger.error("[Boot/%s] %s", label, exc)
        return None


def _boot_tts():
    from tts_engine import TTSEngine
    tts = TTSEngine()
    tts.start()
    tts.ready.wait(8)
    return tts


def _boot_stt():
    from stt_engine import STTEngine, STTConfig
    return STTEngine(
        cfg=STTConfig(use_local=True, confidence_threshold=0.45),
    )


def _boot_recorder():
    from audio_input import AudioConfig, CommandRecorder
    cfg = AudioConfig(mic_gain=1.3, cmd_max_s=14.0, cmd_silence_s=1.4)
    return CommandRecorder(threshold=2000, cfg=cfg)


def _boot_memory():
    from memory import Memory
    return Memory()


def _boot_devices():
    from device_manager import DeviceManager
    dm = DeviceManager()
    dm.connect_all()
    return dm


def _boot_intent_parser():
    from intent_parser import IntentParser
    return IntentParser()


def _boot_brain():
    from brain import BrainOrchestrator
    return BrainOrchestrator()


def _boot_personality(memory):
    from personality import PersonalityEngine
    saved_mode = "companion"
    if memory:
        saved_mode = memory.preference("personality_mode", "companion") or "companion"
    return PersonalityEngine(mode=saved_mode, owner=OWNER)


def _boot_scheduler(speak_fn):
    from scheduler import Scheduler
    sched = Scheduler(speak_fn=speak_fn, poll_interval=20.0)
    sched.start()
    # Set up default daily routines
    wake_time = "04:00"
    try:
        sched.setup_defaults(wake_time)
    except Exception as e:
        logger.warning("[Scheduler] setup_defaults failed: %s", e)
    return sched


def _boot_executor(dm, memory, brain, personality, scheduler=None):
    from action_executor import ActionExecutor

    def llm_fn(text: str) -> str:
        """LLM fallback for free-form conversation — goes through brain."""
        if brain is None:
            return "My local neural core is offline, Sir."
        from intent_parser import IntentResult
        dummy_intent = IntentResult(intent="llm_chat", raw=text, confidence=0.5)
        decision = brain.decide(dummy_intent, text, memory=memory)
        return decision.response or "I'm not sure what to say, Sir."

    return ActionExecutor(
        device_manager=dm,
        memory=memory,
        llm_fn=llm_fn,
        scheduler=scheduler,
        personality=personality,
    )


# ══════════════════════════════════════════════════════════════════════════════
# SPEAK HELPER
# ══════════════════════════════════════════════════════════════════════════════

def _speak(tts, text: str, max_chars: int = 500) -> None:
    """
    Speak text via TTS.
    NOTE: TTSEngine.run() already prints [JARVIS]: to stdout.
          We only print here if TTS is unavailable (text-mode fallback).
    """
    if not text:
        return
    spoken = text[:max_chars] + ("..." if len(text) > max_chars else "")
    logger.info("[Output] JARVIS: %s", spoken)
    
    if tts:
        try:
            tts.say_sync(spoken, timeout=20.0)
            logger.info("[TTS] Spoke successfully.")
        except Exception as e:
            logger.error("[TTS] Speak failed: %s. Retrying via print.", e)
            print(f"\n  [JARVIS]: {spoken}\n", flush=True)
    else:
        # No TTS — terminal output only
        print(f"\n  [JARVIS]: {spoken}\n", flush=True)


def _beep(freq: int = 1000, ms: int = 200) -> None:
    """Short audio cue (Windows only, safe fallback elsewhere)."""
    try:
        import winsound
        winsound.Beep(freq, ms)
    except Exception:
        pass


# ══════════════════════════════════════════════════════════════════════════════
# MAIN PIPELINE LOOP
# ══════════════════════════════════════════════════════════════════════════════

def main() -> None:
    _banner()
    print("[BOOT SEQUENCE]\n")

    # ── 1. Boot all systems ───────────────────────────────────────────────────
    tts         = _try("TTS",           _boot_tts)
    stt         = _try("STT",           _boot_stt)
    recorder    = _try("Microphone",    _boot_recorder)
    memory      = _try("Memory",        _boot_memory)
    dm          = _try("Devices",       _boot_devices)
    parser      = _try("IntentParser",  _boot_intent_parser)
    brain       = _try("Brain",         _boot_brain)
    personality = _try("Personality",   lambda: _boot_personality(memory))

    # Scheduler needs a speak function — wire it up now that TTS is ready
    def _sched_speak(text: str):
        _speak(tts, text)

    scheduler = _try("Scheduler", lambda: _boot_scheduler(_sched_speak))
    executor  = _try("Executor",  lambda: _boot_executor(dm, memory, brain, personality, scheduler))
    if scheduler and executor:
        scheduler.set_executor(executor)
        if memory:
            try:
                scheduler.load_routines_from_db(memory)
            except Exception as exc:
                logger.warning("[Scheduler] Failed to load saved routines: %s", exc)

    # ── 2. Determine input mode ───────────────────────────────────────────────
    voice_mode = recorder is not None and stt is not None
    text_mode  = not voice_mode

    if text_mode:
        print("\n[!] Microphone/STT unavailable. Falling back to TEXT INPUT mode.")
        logger.warning("[Main] Voice unavailable — running in text mode.")

    # ── 3. Boot greeting ──────────────────────────────────────────────────────
    hour = datetime.datetime.now().hour
    if personality:
        greeting = personality.greet(hour)
    else:
        if 5 <= hour < 12:   greeting = "Good morning Sir. JARVIS is online."
        elif 12 <= hour < 17: greeting = "Good afternoon Sir. What do you need?"
        elif 17 <= hour < 21: greeting = "Good evening Sir. JARVIS is ready."
        else:                 greeting = "Hi Sir. Late night session? JARVIS here."

    print("\n" + "=" * 62)
    print("  JARVIS ONLINE  —  " + ("VOICE MODE" if voice_mode else "TEXT MODE"))
    print("  Say 'stop' or Ctrl+C to exit.")
    print("=" * 62 + "\n")

    _speak(tts, greeting)

    # ── 4. Main loop ──────────────────────────────────────────────────────────
    error_count = 0
    sleeping = False   # Sleep mode flag for continuous listening control

    while True:
        try:
            # ── STAGE 1: Get user input ───────────────────────────────────────
            if voice_mode:
                if sleeping:
                    print("[SLEEPING] Waiting for 'wake up jarvis'...", flush=True)
                else:
                    print("[LISTENING] Speak your command... (Say 'sleep' to pause)", flush=True)
                
                # Only beep if we are awake
                if not sleeping:
                    _beep(1000, 250)

                wav_bytes = recorder.record()
                if not wav_bytes:
                    continue

                _beep(1500, 150)
                print("[STT] Transcribing...", flush=True)

                stt_result = stt.transcribe(wav_bytes)
                raw_text = stt_result.text.strip()

                if not raw_text or len(raw_text) < 2:
                    print("[STT] Empty — speak louder or more clearly.")
                    continue

                if stt_result.low_confidence:
                    print(f"[STT] Low confidence ({stt_result.confidence:.2f}) — please repeat.", flush=True)
                    _speak(tts, "I didn't catch that clearly. Please say it again.")
                    continue

                user_text = _fix_stt(raw_text)
                print(f"  [YOU]: {user_text}", flush=True)

                # Skip noise transcriptions
                if user_text.lower() in _VOICE_NOISE_SET:
                    print("[STT] Ignoring filler/noise transcription.", flush=True)
                    continue

                # Sleep mode logic
                if sleeping:
                    if "wake up" in user_text.lower() or "jarvis wake up" in user_text.lower():
                        sleeping = False
                        _speak(tts, "I am awake and listening, Sir.")
                    continue
                else:
                    if user_text.lower() in {"sleep", "go to sleep", "stop listening", "pause listening"}:
                        sleeping = True
                        _speak(tts, "Going to sleep, Sir. Wake me when you need me.")
                        continue

                # Voice Security - Reject commands starting with "she said", "he said", "they said"
                # (Simple structural filter to prevent answering background conversation)
                if any(user_text.lower().startswith(x) for x in ["he said", "she said", "they said", "what if"]):
                    logger.info("[Security] Ignored background conversation pattern: %s", user_text)
                    continue

            else:
                # Text input fallback
                try:
                    user_text = input("\n[YOU]: ").strip()
                except (KeyboardInterrupt, EOFError):
                    print("\n[SHUTDOWN] Ctrl+C received.")
                    break

                if not user_text:
                    continue
                user_text = _fix_stt(user_text)  # apply corrections even for text

            # ── STAGE 2: Mood detection (proactive empathy) ───────────────────
            mood_response = None
            if personality:
                mood_response = personality.process_input(user_text)
                if mood_response:
                    _speak(tts, mood_response)
                    # Log mood to memory
                    if memory:
                        from personality import detect_mood
                        mood = detect_mood(user_text)
                        try:
                            from memory_pkg.memory_manager import MemoryManager
                            mm = MemoryManager()
                            mm.log_emotion(
                                source="text_analysis",
                                mood=mood.mood,
                                intensity=mood.intensity,
                            )
                        except Exception:
                            pass

            # ── STAGE 3: Multi-Command Intent Parsing (Phase 2) ──────────────
            if parser:
                intents = parser.parse_multi(user_text)
            else:
                from intent_parser import IntentResult
                intents = [IntentResult(intent="llm_chat", raw=user_text, confidence=0.5)]

            logger.info("[Main] Parsed %d intent(s).", len(intents))

            # ── STAGE 4: Memory — store user turn (unified source of truth) ──
            if memory:
                memory.add_turn("user", user_text)

            # ── STAGE 5 & 6: Loop over each sub-intent ────────────────────────
            should_stop = False
            for intent in intents:
                logger.info("[Main] Intent: %s | conf=%.2f", intent.intent, intent.confidence)
                
                # --- DEBUG PRINT ---
                print(f"  [DEBUG] Parsed Intent: {intent.intent} | Confidence: {intent.confidence:.2f}", flush=True)

                # Brain decision — memory passed for unified LLM context
                if brain:
                    decision = brain.decide(intent, user_text, memory=memory)
                else:
                    from brain import BrainDecision
                    if intent.intent == "stop":
                        decision = BrainDecision(type="stop", intent=intent)
                    elif intent.intent == "llm_chat":
                        decision = BrainDecision(
                            type="conversation", intent=intent,
                            response="I'm running without my brain module, Sir."
                        )
                    else:
                        decision = BrainDecision(type="action", intent=intent)

                logger.info("[Main] Brain: type=%s reason=%r",
                            decision.type, getattr(decision, "reason", ""))

                # ── Route decision ─────────────────────────────────────────────
                if decision.type == "stop":
                    _speak(tts, "Shutting down all systems. Goodbye, Sir.")
                    should_stop = True
                    break

                elif decision.type == "conversation":
                    response = decision.response or "I have nothing to add, Sir."
                    if personality:
                        response = personality.wrap(response)
                    _speak(tts, response)
                    if memory:
                        memory.add_turn("assistant", response)
                        memory.log(intent.intent, user_text, response, success=True)

                elif decision.type == "action":
                    if executor:
                        result = executor.execute(decision.intent)
                        print(f"  [DEBUG] Action Executed -> {result}", flush=True)
                    else:
                        result = f"Action executor offline. Wanted: {intent.intent}"

                    if result == "__STOP__":
                        _speak(tts, "Shutting down. Goodbye, Sir.")
                        should_stop = True
                        break

                    if personality and result:
                        result = personality.wrap(result)
                    if result:
                        _speak(tts, result)
                    if memory:
                        memory.add_turn("assistant", result)
                        memory.log(intent.intent, user_text, result, success=True)

                elif decision.type == "clarification":
                    clarify = decision.response or "Could you be more specific, Sir?"
                    if personality:
                        clarify = personality.wrap(clarify)
                    _speak(tts, clarify)
                    if memory:
                        memory.add_turn("assistant", clarify)
                    # Stop further sub-intents until user provides the answer
                    break

            if should_stop:
                break

            error_count = 0  # reset on success

        except KeyboardInterrupt:
            print("\n\n[SHUTDOWN] Ctrl+C received.")
            _speak(tts, "Shutting down. Goodbye, Sir.")
            break

        except Exception as exc:
            error_count += 1
            logger.error("[Main] Loop error #%d: %s", error_count, exc, exc_info=True)
            print(f"\n[ERROR] {exc}")

            if error_count >= 5:
                msg = "I'm experiencing repeated errors, Sir. Resetting internal state."
                _speak(tts, msg)
                error_count = 0
                time.sleep(2)
            else:
                time.sleep(0.3)

    # ── Cleanup ───────────────────────────────────────────────────────────────
    print("\n[JARVIS] Shutting down gracefully...")
    if tts:
        tts.stop()
    print("[JARVIS] Session ended.")


if __name__ == "__main__":
    main()
