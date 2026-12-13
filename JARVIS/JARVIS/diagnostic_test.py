"""
JARVIS Diagnostic Test
========================
Verifies every module loads correctly and the full pipeline works.

Run from the JARVIS/JARVIS/ directory:
    python diagnostic_test.py

Exit code 0 = all pass, 1 = failures found.
"""

import os
import sys
import datetime

os.chdir(os.path.dirname(os.path.abspath(__file__)))
from dotenv import load_dotenv
load_dotenv()

PASS = "[PASS]"
FAIL = "[FAIL]"
SKIP = "[SKIP]"
WARN = "[WARN]"

results = []

def test(name: str, fn):
    try:
        note = fn()
        status = PASS
        msg = note or ""
    except Exception as e:
        import traceback
        status = FAIL
        msg = str(e)
        traceback.print_exc()
    results.append((status, name, msg))
    print(f"  {status} {name}" + (f"  -- {msg}" if msg else ""))
    return status == PASS

print()
print("=" * 62)
print("  JARVIS FULL DIAGNOSTIC TEST")
print(f"  {datetime.datetime.now().strftime('%A %d %B %Y  %I:%M %p')}")
print("=" * 62)

# ── 1. ENV / Config ───────────────────────────────────────────────────────────
print("\n[GROUP 1] Config & Environment")

def _t_config():
    from config import GROQ_API_KEY, ELEVENLABS_API_KEY, OPENWEATHER_API_KEY
    parts = []
    parts.append("GROQ=" + ("SET" if GROQ_API_KEY and "your_" not in str(GROQ_API_KEY) else "MISSING"))
    parts.append("ELEVEN=" + ("SET" if ELEVENLABS_API_KEY and "your_" not in str(ELEVENLABS_API_KEY) else "MISSING"))
    parts.append("OWM=" + ("SET" if OPENWEATHER_API_KEY and "your_" not in str(OPENWEATHER_API_KEY) else "MISSING"))
    return "  ".join(parts)

test("Config loads", _t_config)

# ── 2. TTS Engine ─────────────────────────────────────────────────────────────
print("\n[GROUP 2] Voice Pipeline")

def _t_tts():
    from tts_engine import TTSEngine
    t = TTSEngine()
    assert hasattr(t, "_eleven_ok"), "_eleven_ok attribute missing"
    assert hasattr(t, "say_sync"), "say_sync method missing"
    return "pyttsx3 fallback ready"

test("TTS Engine", _t_tts)

def _t_stt():
    from stt_engine import STTEngine, STTConfig
    # Don't actually init (needs API key) — just check importable
    return "import OK"

test("STT Engine", _t_stt)

def _t_audio():
    from audio_input import AudioConfig, CommandRecorder, WakeDetector
    cfg = AudioConfig()
    assert cfg.sample_rate == 16000
    return "AudioConfig OK"

test("Audio Input", _t_audio)

# ── 3. Memory System ─────────────────────────────────────────────────────────
print("\n[GROUP 3] Memory System")

def _t_memory():
    from memory import Memory, Contact, Note
    m = Memory()
    # Short-term
    m.add_turn("user", "test input")
    m.add_turn("assistant", "test output")
    ctx = m.conversation_context(5)
    assert len(ctx) >= 2, f"Expected >= 2 turns, got {len(ctx)}"
    # Preferences
    m.set_preference("test_key", "test_value")
    val = m.preference("test_key")
    assert val == "test_value", f"Got {val}"
    return f"{len(ctx)} turns in context"

test("Memory (short+long term)", _t_memory)

def _t_memory_manager():
    from memory_pkg.memory_manager import MemoryManager
    mm = MemoryManager()
    mm.add_short_term("user", "hello test")
    entries = mm.get_short_term(limit=5)
    assert len(entries) >= 1
    return f"{len(entries)} entries in short-term"

test("MemoryManager (JSON store)", _t_memory_manager)

# ── 4. Intent Parser ─────────────────────────────────────────────────────────
print("\n[GROUP 4] Intent Parser  (SINGLE SOURCE OF TRUTH)")

def _t_intent_rules():
    from intent_parser import IntentParser, IntentResult
    p = IntentParser(groq_client=None)  # rule-only mode

    cases = [
        ("open youtube",           "open_url"),
        ("what time is it",        "get_time"),
        ("what is today's date",   "get_date"),
        ("play despacito",         "youtube_play"),
        ("volume up",              "volume_up"),
        ("take screenshot",        "take_screenshot"),
        ("stop",                   "stop"),
        ("search for python tips", "search_web"),
        ("hello jarvis",           "llm_chat"),   # no rule -> llm_chat
    ]

    failures = []
    for cmd, expected in cases:
        r = p.parse(cmd)
        if r.intent != expected:
            failures.append(f"'{cmd}' -> {r.intent!r} (expected {expected!r})")

    if failures:
        raise AssertionError("\n  ".join(failures))
    return f"{len(cases)} rules tested"

test("Intent rules", _t_intent_rules)

# ── 5. Personality Engine ────────────────────────────────────────────────────
print("\n[GROUP 5] Personality & Mood")

def _t_personality():
    from personality import PersonalityEngine, detect_mood
    pe = PersonalityEngine(mode="professional", owner="Dhayalan")
    greeting = pe.greet(datetime.datetime.now().hour)
    assert len(greeting) > 5

    # Mood detection
    sad_mood = detect_mood("I am so tired and exhausted and stressed")
    assert sad_mood.mood == "negative", f"Got {sad_mood.mood}"

    happy_mood = detect_mood("This is amazing and I feel brilliant")
    assert happy_mood.mood == "positive", f"Got {happy_mood.mood}"

    # Wrapping
    wrapped = pe.wrap("Opening Chrome.")
    assert "Chrome" in wrapped, f"Wrap removed content: {wrapped}"

    return f"greeting={greeting[:40]!r}"

test("Personality Engine", _t_personality)

# ── 6. Device Manager ────────────────────────────────────────────────────────
print("\n[GROUP 6] Device Control")

def _t_devices():
    from device_manager import DeviceManager, LaptopDevice, BrowserDevice
    dm = DeviceManager()
    assert isinstance(dm.laptop, LaptopDevice)
    return "DeviceManager constructed"

test("Device Manager", _t_devices)

def _t_laptop():
    from device_manager import LaptopDevice
    lp = LaptopDevice()
    status = lp.status()
    assert "Laptop" in status or "CPU" in status
    return status[:50]

test("Laptop Device (status)", _t_laptop)

# ── 7. Brain ─────────────────────────────────────────────────────────────────
print("\n[GROUP 7] Brain / Decision Layer")

def _t_brain_import():
    from brain import BrainOrchestrator, BrainDecision
    b = BrainOrchestrator()
    assert hasattr(b, "decide")
    assert hasattr(b, "bus")
    return "BrainOrchestrator OK"

test("Brain (import + construct)", _t_brain_import)

def _t_brain_decide_action():
    from brain import BrainOrchestrator
    from intent_parser import IntentParser
    b = BrainOrchestrator()
    p = IntentParser(groq_client=None)
    intent = p.parse("open youtube")
    decision = b.decide(intent, "open youtube")
    assert decision.type == "action", f"Expected 'action', got '{decision.type}'"
    assert decision.intent.intent == "open_url"
    return f"decision.type={decision.type!r}"

test("Brain decide -> action (open youtube)", _t_brain_decide_action)

def _t_brain_decide_stop():
    from brain import BrainOrchestrator
    from intent_parser import IntentParser
    b = BrainOrchestrator()
    p = IntentParser(groq_client=None)
    intent = p.parse("stop")
    decision = b.decide(intent, "stop")
    assert decision.type == "stop", f"Expected 'stop', got '{decision.type}'"
    return "stop signal correctly identified"

test("Brain decide -> stop", _t_brain_decide_stop)

def _t_learning_agent():
    from brain.learning_agent import LearningAgent
    from intent_parser import IntentResult
    from brain.message_bus import MessageBus, Message
    la = LearningAgent()  # no persistent memory
    bus = MessageBus()
    bus.post(Message(role="user", content="open youtube", sender="user"))
    intent = IntentResult(intent="open_url", targets=["youtube"], raw="open youtube")
    obs = la.observe_turn(bus, intent)
    assert obs is not None
    assert obs.habit_id.startswith("intent::")
    return f"habit_id={obs.habit_id!r}"

test("Learning Agent (in-memory fallback)", _t_learning_agent)

# ── 8. Action Executor ───────────────────────────────────────────────────────
print("\n[GROUP 8] Action Executor")

def _t_executor_import():
    from action_executor import ActionExecutor
    return "import OK"

test("ActionExecutor import", _t_executor_import)

def _t_executor_time():
    from action_executor import ActionExecutor
    from device_manager import DeviceManager
    from memory import Memory
    from intent_parser import IntentResult

    dm = DeviceManager()
    mem = Memory()
    ex = ActionExecutor(device_manager=dm, memory=mem)

    intent = IntentResult(intent="get_time", raw="what time is it")
    result = ex.execute(intent)
    assert result, "No result from executor"
    # Should contain time-related text
    return result[:60]

test("Executor: get_time", _t_executor_time)

def _t_executor_system_info():
    from action_executor import ActionExecutor
    from device_manager import DeviceManager
    from memory import Memory
    from intent_parser import IntentResult

    dm = DeviceManager()
    mem = Memory()
    ex = ActionExecutor(device_manager=dm, memory=mem)

    intent = IntentResult(intent="system_info", raw="system status")
    result = ex.execute(intent)
    assert result
    return result[:60]

test("Executor: system_info", _t_executor_system_info)

# ── 9. Scheduler ─────────────────────────────────────────────────────────────
print("\n[GROUP 9] Scheduler")

def _t_scheduler():
    from scheduler import Scheduler
    messages = []
    sched = Scheduler(speak_fn=lambda t: messages.append(t), poll_interval=9999)
    sched.start()

    from datetime import datetime, timedelta
    fire_at = datetime.now() + timedelta(seconds=2)
    result = sched.add_alarm("Test Alarm", fire_at)
    assert "Alarm set" in result
    return result

test("Scheduler (add alarm)", _t_scheduler)

# ── 10. GROQ API Live ────────────────────────────────────────────────────────
print("\n[GROUP 10] Groq API Live Call")

def _t_groq_live():
    from config import GROQ_API_KEY, GROQ_MODEL
    if not GROQ_API_KEY or "your_" in str(GROQ_API_KEY):
        return "(skipped — no API key)"
    from groq import Groq
    client = Groq(api_key=GROQ_API_KEY)
    r = client.chat.completions.create(
        model=GROQ_MODEL or "llama-3.3-70b-versatile",
        messages=[{"role": "user", "content": "Reply with exactly: JARVIS_ONLINE"}],
        max_tokens=15,
        temperature=0.0,
    )
    reply = r.choices[0].message.content.strip()
    return f"Got: {reply!r}"

test("Groq API (live)", _t_groq_live)

# ── 11. Full Pipeline (no audio) ─────────────────────────────────────────────
print("\n[GROUP 11] Full Pipeline Integration (no audio)")

def _t_full_pipeline():
    from intent_parser import IntentParser
    from brain import BrainOrchestrator
    from action_executor import ActionExecutor
    from device_manager import DeviceManager
    from memory import Memory
    from personality import PersonalityEngine
    from tts_engine import TTSEngine

    mem  = Memory()
    dm   = DeviceManager()
    pe   = PersonalityEngine(mode="professional")
    p    = IntentParser(groq_client=None)
    b    = BrainOrchestrator()
    ex   = ActionExecutor(device_manager=dm, memory=mem, personality=pe)

    # Test: "what time is it"
    user_text = "what time is it"
    intent    = p.parse(user_text)
    decision  = b.decide(intent, user_text)

    assert decision.type == "action", f"Expected action, got {decision.type}"

    result  = ex.execute(decision.intent)
    wrapped = pe.wrap(result) if result else ""

    mem.add_turn("user", user_text)
    mem.add_turn("assistant", wrapped)
    ctx = mem.conversation_context(4)

    assert wrapped, "Empty response"
    assert len(ctx) >= 2
    return f"Response: {wrapped[:50]!r}"

test("Full pipeline: time query", _t_full_pipeline)

def _t_pipeline_youtube():
    from intent_parser import IntentParser
    from brain import BrainOrchestrator

    p = IntentParser(groq_client=None)
    b = BrainOrchestrator()

    user_text = "open youtube"
    intent    = p.parse(user_text)
    decision  = b.decide(intent, user_text)

    assert decision.type == "action"
    assert decision.intent.intent == "open_url"
    assert "youtube" in str(decision.intent.targets).lower()
    return f"intent={decision.intent.intent!r} targets={decision.intent.targets}"

test("Full pipeline: open youtube", _t_pipeline_youtube)

# ══════════════════════════════════════════════════════════════════════════════
# SUMMARY
# ══════════════════════════════════════════════════════════════════════════════
total  = len(results)
passed = sum(1 for r in results if r[0] == PASS)
failed = [r for r in results if r[0] == FAIL]

print()
print("=" * 62)
print(f"  RESULTS:  {passed}/{total} PASSED")

if failed:
    print(f"\n  FAILURES ({len(failed)}):")
    for _, name, msg in failed:
        print(f"    x  {name}")
        if msg:
            print(f"       {msg[:100]}")
    print()
    print("  STATUS: JARVIS needs fixes before running.")
else:
    print()
    print("  STATUS: ALL SYSTEMS OPERATIONAL")
    print("  Run:  python main.py")

print("=" * 62 + "\n")
sys.exit(0 if not failed else 1)
