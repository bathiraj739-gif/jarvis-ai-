"""
JARVIS Intent Parser — Rule-Based + Ollama LLM Fallback
Covers all action intents. Fuzzy-tolerant for voice input.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

logger = logging.getLogger("JARVIS.Intent")

# ── Known website mapping ─────────────────────────────────────────────────────
KNOWN_SITES: Dict[str, str] = {
    "google":        "https://google.com",
    "youtube":       "https://youtube.com",
    "facebook":      "https://facebook.com",
    "instagram":     "https://instagram.com",
    "twitter":       "https://twitter.com",
    "x":             "https://x.com",
    "reddit":        "https://reddit.com",
    "github":        "https://github.com",
    "gmail":         "https://mail.google.com",
    "whatsapp":      "https://web.whatsapp.com",
    "netflix":       "https://netflix.com",
    "chatgpt":       "https://chatgpt.com",
    "chat gpt":      "https://chatgpt.com",
    "openai":        "https://openai.com",
    "amazon":        "https://amazon.com",
    "flipkart":      "https://flipkart.com",
    "linkedin":      "https://linkedin.com",
    "stackoverflow": "https://stackoverflow.com",
    "stack overflow":"https://stackoverflow.com",
    "wikipedia":     "https://wikipedia.org",
    "gemini":        "https://gemini.google.com",
    "spotify":       "https://open.spotify.com",
    "canva":         "https://canva.com",
    "notion":        "https://notion.so",
    "figma":         "https://figma.com",
    "trello":        "https://trello.com",
}

# ── Known app keywords ────────────────────────────────────────────────────────
KNOWN_APPS = [
    "chrome", "google chrome", "edge", "microsoft edge", "firefox", "brave",
    "vscode", "vs code", "visual studio code",
    "pycharm", "intellij", "android studio",
    "notepad", "wordpad", "calculator", "paint", "mspaint",
    "explorer", "file explorer", "this pc",
    "task manager", "taskmgr",
    "cmd", "command prompt", "terminal", "windows terminal", "powershell",
    "discord", "telegram", "zoom", "whatsapp", "teams",
    "spotify", "vlc", "media player",
    "word", "microsoft word", "excel", "powerpoint", "outlook",
    "xampp", "mysql workbench", "dbeaver", "postman",
    "git bash",
]

# ── Stop phrases ──────────────────────────────────────────────────────────────
STOP_PHRASES = [
    "stop", "quit", "exit", "goodbye", "shut down", "power off",
    "jarvis stop", "turn off", "goodbye jarvis",
]

_SPLIT_RE = re.compile(
    r"\s*(?:,\s*(?:and\s+then|then|and)\s+|,\s*(?=(?:open|launch|go to|search|set|lower|raise|turn|type|close|mute)\b)|\s+(?:and\s+then|then|and)\s+|;\s*)\s*",
    re.IGNORECASE,
)

# ── WAKE WORD PREFIX CLEANER ──────────────────────────────────────────────────
_WAKE_PREFIXES = [
    "hey jarvis", "ok jarvis", "okay jarvis", "yo jarvis", "hi jarvis",
    "hello jarvis", "jarvis", "javas", "travis", "service"
]


@dataclass
class IntentResult:
    intent:     str
    targets:    List[str]       = field(default_factory=list)
    query:      Optional[str]   = None
    raw:        str             = ""
    confidence: float           = 1.0
    extra:      Dict[str, Any]  = field(default_factory=dict)

    def __str__(self) -> str:
        return (
            f"Intent({self.intent!r}, targets={self.targets}, "
            f"query={self.query!r}, conf={self.confidence:.2f})"
        )


def split_commands(text: str) -> List[str]:
    parts = _SPLIT_RE.split(text.strip())
    return [p.strip() for p in parts if p.strip()]


def _clean(text: str) -> str:
    """Lowercase, strip punctuation, quotes, remove wake-word prefixes."""
    t = text.lower().strip()
    t = t.strip("\"'“”‘’`")
    t = re.sub(r"[,!?.]+", " ", t)
    t = re.sub(r"[\"\'“”‘’`]+", " ", t)
    t = re.sub(r"\s+", " ", t).strip()
    for ww in _WAKE_PREFIXES:
        # Remove if the text starts with the wake word
        if t.startswith(ww):
            t = t[len(ww):].strip(" ,.")
            break
    for pfx in ("can you please ", "could you please ", "please ", "can you ", "could you ", "would you ", "kindly ", "i will ", "i want to ", "i'd like to ", "i need to "):
        if t.startswith(pfx):
            t = t[len(pfx):].strip()
            break
    return t.strip()


def _rule_parse(t: str, raw: str) -> Optional[IntentResult]:  # noqa: C901
    """Fast rule-based intent parsing. Returns None if no rule matches."""

    print(f"  [INTENT PARSE] Input: '{t}'", flush=True)

    # ── STOP ──────────────────────────────────────────────────────────────────
    if any(t == p or t.startswith(p + " ") for p in STOP_PHRASES):
        return IntentResult(intent="stop", raw=raw, confidence=1.0)

    # ── TIME / DATE ────────────────────────────────────────────────────────────
    if any(x in t for x in ["what time", "current time", "time now",
                             "what's the time", "tell me the time", "what is the time",
                             "time is it", "give me the time"]):
        return IntentResult(intent="get_time", raw=raw, confidence=1.0)
    if any(x in t for x in ["what date", "today's date", "what day",
                             "what is today", "today date", "what is the date",
                             "tell me the date"]):
        return IntentResult(intent="get_date", raw=raw, confidence=1.0)

    # ── SYSTEM STATUS / INFO ───────────────────────────────────────────────────
    if any(x in t for x in ["system status", "status check", "device status"]):
        return IntentResult(intent="system_status", raw=raw, confidence=1.0)
    if any(x in t for x in ["cpu", "ram", "memory usage", "system info",
                             "performance", "how's the pc", "how is the pc"]):
        return IntentResult(intent="system_info", raw=raw, confidence=1.0)

    # ── WEATHER ────────────────────────────────────────────────────────────────
    if "weather" in t:
        city = re.sub(
            r"(weather in|weather at|weather for|how is the weather|what is the weather|weather)",
            "", t
        ).strip()
        city = re.sub(r"\b(in|at|for|the|is|how|what)\b", "", city).strip()
        return IntentResult(
            intent="get_weather",
            targets=[city] if city else [],
            raw=raw,
            confidence=1.0,
            extra={"needs": [] if city else ["city_name"]},
        )

    # ── WEB SEARCH (Check explicit search first) ────────────────────────────────
    for pfx in ["search for", "google search for", "search google for",
                "google for", "look up", "search"]:
        if t.startswith(pfx + " "):
            q = t[len(pfx):].strip().strip(".,")
            if q:
                return IntentResult(intent="search_web", query=q, raw=raw, confidence=1.0)

    # ── NEWS ───────────────────────────────────────────────────────────────────
    if any(x in t for x in ["get news", "tell me the news", "what's the news", "what is the news", "latest news", "today's headlines", "news headlines", "read news", "show news"]):
        return IntentResult(intent="get_news", raw=raw, confidence=1.0)

    # ── VOLUME ─────────────────────────────────────────────────────────────────
    # Exact volume percentage: "set volume to 30%", "volume to 30%", "lower the volume to 30%", "turn volume to 30%"
    vol_match = re.search(r"(?:set|turn|change|adjust|put|lower|raise|bring)?\s*(?:the\s+)?volume\s+(?:to\s+|at\s+)?(\d{1,3})\s*%?", t)
    if vol_match and vol_match.group(1):
        try:
            percent = int(vol_match.group(1))
            if 0 <= percent <= 100:
                return IntentResult(
                    intent="set_volume",
                    targets=[str(percent)],
                    query=str(percent),
                    raw=raw,
                    confidence=1.0
                )
        except ValueError:
            pass

    if any(x in t for x in ["volume up", "louder", "turn up", "increase volume", "raise volume"]):
        return IntentResult(intent="volume_up", raw=raw, confidence=1.0)
    if any(x in t for x in ["volume down", "quieter", "turn down", "decrease volume", "lower volume"]):
        return IntentResult(intent="volume_down", raw=raw, confidence=1.0)
    if any(x in t for x in ["mute", "silence please", "go quiet", "shut up"]):
        return IntentResult(intent="mute", raw=raw, confidence=1.0)

    # ── SCREENSHOT / LOCK / SCROLL ─────────────────────────────────────────────
    if "screenshot" in t or "capture screen" in t:
        return IntentResult(intent="take_screenshot", raw=raw, confidence=1.0)
    if "lock" in t and any(x in t for x in ["screen", "pc", "computer", "laptop"]):
        return IntentResult(intent="lock_screen", raw=raw, confidence=1.0)
    if "scroll down" in t or "page down" in t:
        return IntentResult(intent="scroll_down", raw=raw, confidence=1.0)
    if "scroll up" in t or "page up" in t:
        return IntentResult(intent="scroll_up", raw=raw, confidence=1.0)

    # ── SHUTDOWN / RESTART ─────────────────────────────────────────────────────
    if "shutdown" in t or ("shut down" in t and any(x in t for x in ["pc", "computer", "laptop", "system"])):
        return IntentResult(intent="shutdown_pc", raw=raw, confidence=1.0)
    if "restart" in t or "reboot" in t:
        return IntentResult(intent="restart_pc", raw=raw, confidence=1.0)

    # ── CLOSE BROWSER ──────────────────────────────────────────────────────────
    if any(x in t for x in ["close browser", "close chrome", "close edge", "close firefox"]):
        return IntentResult(intent="close_browser", raw=raw, confidence=1.0)

    # ── ALARMS ────────────────────────────────────────────────────────────────
    if any(x in t for x in ["set alarm", "alarm for", "remind me",
                             "set reminder", "set a reminder", "reminder for",
                             "alarm at", "wake me"]):
        return IntentResult(intent="set_alarm", raw=raw, query=t, confidence=1.0)
    if any(x in t for x in ["list alarm", "show alarm", "what alarms", "my alarms"]):
        return IntentResult(intent="list_alarms", raw=raw, confidence=1.0)

    # ── NOTES ──────────────────────────────────────────────────────────────────
    note_create = re.search(
        r"(?:create note|save note|add note|note down|remember this|write this down|take a note|make a note|note this)[:\s]+(.+)?",
        t
    )
    if note_create:
        body = note_create.group(1).strip() if note_create.group(1) else ""
        return IntentResult(
            intent="create_note",
            query=body or None,
            raw=raw,
            confidence=1.0,
            extra={"needs": ["note_text"] if not body else []},
        )

    if any(x in t for x in ["read notes", "show notes", "my notes", "list notes",
                             "what are my notes", "show my notes", "open notes"]):
        return IntentResult(intent="read_notes", raw=raw, confidence=1.0)

    # ── YOUTUBE ────────────────────────────────────────────────────────────────
    if "youtube" in t:
        play_triggers = [
            "open youtube and play", "play on youtube", "on youtube play",
            "youtube play", "play youtube",
        ]
        for pfx in play_triggers:
            if pfx in t:
                q = t.replace(pfx, "").strip().strip(".,")
                if q:
                    return IntentResult(intent="youtube_play", query=q, raw=raw,
                                        targets=["youtube"], confidence=1.0)
        m = re.search(r"play\s+(.+?)\s+on\s+youtube", t)
        if m:
            return IntentResult(intent="youtube_play", query=m.group(1).strip(),
                                raw=raw, targets=["youtube"], confidence=1.0)
        for pfx in ["search youtube for", "youtube search for", "find on youtube",
                    "search youtube", "youtube search"]:
            if pfx in t:
                q = t.replace(pfx, "").strip()
                if q:
                    return IntentResult(intent="youtube_search", query=q, raw=raw,
                                        targets=["youtube"], confidence=1.0)
        return IntentResult(intent="open_url", targets=["youtube"],
                            extra={"url": KNOWN_SITES["youtube"]}, raw=raw, confidence=1.0)

    # ── PLAY → auto-YouTube ────────────────────────────────────────────────────
    m = re.search(r"\bplay\b\s+(.+)", t)
    if m:
        q = m.group(1).strip()
        skip = {"a video", "it", "something", "music", "a song", "the song", "the video"}
        song = q if (q and q not in skip and len(q) > 2) else "top songs 2025"
        return IntentResult(intent="youtube_play", query=song, raw=raw,
                            targets=["youtube"], confidence=0.9)

    # ── WEB SEARCH ────────────────────────────────────────────────────────────
    for pfx in ["search for", "google search for", "search google for",
                "google for", "look up", "search"]:
        if t.startswith(pfx + " "):
            q = t[len(pfx):].strip().strip(".,")
            if q:
                return IntentResult(intent="search_web", query=q, raw=raw, confidence=1.0)

    # ── NOTEPAD ────────────────────────────────────────────────────────────────
    if "notepad" in t:
        type_text = ""
        for sep in [" and write ", " and type ", " write ", " type ", " and say "]:
            if sep in t:
                type_text = t.split(sep, 1)[1].strip()
                break
        if type_text:
            return IntentResult(intent="notepad_write", query=type_text,
                                targets=["notepad"], raw=raw, confidence=1.0)
        return IntentResult(intent="open_app", targets=["notepad"], raw=raw, confidence=1.0)

    # ── CALCULATOR ────────────────────────────────────────────────────────────
    if "calculator" in t:
        return IntentResult(intent="open_app", targets=["calculator"], raw=raw, confidence=1.0)

    # ── TYPE / CLICK ──────────────────────────────────────────────────────────
    for pfx in ["type ", "write ", "enter text ", "input "]:
        if t.startswith(pfx):
            txt = t[len(pfx):].strip()
            if txt:
                return IntentResult(intent="type_text", query=txt, raw=raw, confidence=1.0)

    m = re.search(r"\bclick\s+(?:on\s+)?(.+)", t)
    if m:
        return IntentResult(intent="click", query=m.group(1).strip(), raw=raw, confidence=0.9)

    # ── OPEN / LAUNCH — WEBSITES AND APPS ─────────────────────────────────────
    open_prefixes = ["open", "launch", "go to", "navigate to", "visit",
                     "start", "take me to", "show me", "run", "bring up"]
    for pfx in open_prefixes:
        if t == pfx or t.startswith(pfx + " "):
            target = t[len(pfx):].strip().strip(".,")
            if not target:
                continue

            from automation.app_control import resolve_app_name

            # Check known apps first via resolve_app_name (handles typos like 'chorem', 'crome', etc.)
            resolved_app = resolve_app_name(target, cutoff=0.6)
            if resolved_app:
                print(f"  [ACTION] → open_app (resolved): {resolved_app}", flush=True)
                return IntentResult(intent="open_app", targets=[resolved_app],
                                    raw=raw, confidence=1.0)

            # Check known web sites
            for name, url in KNOWN_SITES.items():
                if name == target or name in target.split():
                    print(f"  [ACTION] → open_url: {url}", flush=True)
                    return IntentResult(
                        intent="open_url",
                        targets=[name],
                        extra={"url": url},
                        raw=raw, confidence=1.0,
                    )

            # Check known apps in KNOWN_APPS list
            for app in KNOWN_APPS:
                if app in target:
                    print(f"  [ACTION] → open_app: {app}", flush=True)
                    return IntentResult(intent="open_app", targets=[app],
                                        raw=raw, confidence=1.0)

            # Bare URL (contains dot, no spaces)
            if "." in target and " " not in target:
                url = target if target.startswith("http") else f"https://{target}"
                return IntentResult(intent="open_url", targets=[target],
                                    extra={"url": url}, raw=raw, confidence=0.95)

            # Unknown target — try as app anyway, lower confidence
            print(f"  [ACTION] → open_app (unknown): {target}", flush=True)
            return IntentResult(intent="open_app", targets=[target],
                                raw=raw, confidence=0.80)

    # ── BROWSER / APP SHORTHAND ───────────────────────────────────────────────
    if t in {"open browser", "browser", "launch browser", "open chrome", "go to chrome", "launch chrome", "go to chorem"}:
        return IntentResult(intent="open_app", targets=["chrome"], raw=raw, confidence=1.0)

    from automation.app_control import resolve_app_name
    standalone_app = resolve_app_name(t, cutoff=0.6)
    if standalone_app:
        return IntentResult(intent="open_app", targets=[standalone_app], raw=raw, confidence=1.0)

    return None  # No rule matched → escalate to LLM


# ── LLM fallback via Ollama ───────────────────────────────────────────────────

_LLM_SYSTEM = """\
You are the intent parser for JARVIS, an AI assistant.

Convert the user command into a JSON object:
{
  "intent": "<one of the intents below>",
  "targets": ["<app or site name>"],
  "query": "<optional search / type text>",
  "confidence": 0.9,
  "needs": ["<list of missing params, or empty list>"]
}

FULL INTENT ENUM (use exactly these strings):
  open_app, open_url, close_browser,
  search_web, youtube_play, youtube_search,
  get_time, get_date, get_weather, get_news,
  volume_up, volume_down, set_volume, mute,
  take_screenshot, lock_screen,
  scroll_up, scroll_down,
  type_text, click, notepad_write,
  system_status, system_info,
  set_alarm, list_alarms, open_folder,
  shutdown_pc, restart_pc,
  send_whatsapp, send_telegram, make_call,
  create_note, read_notes,
  llm_chat

Rules:
- Respond with STRICT JSON ONLY. No prose, no markdown code blocks.
- Use "llm_chat" for general questions or conversation.
- If a required parameter is missing put its name in "needs".
- If command is clear, confidence >= 0.85.
- targets is always a list (can be empty).
"""


def _llm_parse(text: str) -> IntentResult:
    """Parse ambiguous commands into a structured intent using Ollama or Groq (GROQ_INTENT_MODEL)."""
    import json as _json
    import requests
    from brain.ollama_agent import is_ollama_available

    # 1. Try Ollama if running locally (fast check with 60s cache)
    if is_ollama_available(timeout=1.0):
        try:
            from brain.ollama_agent import _get_best_model
            model = _get_best_model()

            payload = {
                "model": model,
                "messages": [
                    {"role": "system", "content": _LLM_SYSTEM},
                    {"role": "user",   "content": text},
                ],
                "stream": False,
                "options": {"temperature": 0.1, "num_predict": 150}
            }
            resp = requests.post("http://localhost:11434/api/chat", json=payload, timeout=5)
            resp.raise_for_status()
            raw_json = resp.json().get("message", {}).get("content", "").strip()
            raw_json = re.sub(r"^```[a-z]*\n?", "", raw_json)
            raw_json = re.sub(r"\n?```$", "", raw_json)
            data = _json.loads(raw_json)
            result = IntentResult(
                intent=str(data.get("intent", "llm_chat")),
                targets=list(data.get("targets", [])),
                query=data.get("query") or None,
                raw=text,
                confidence=float(data.get("confidence", 0.75)),
                extra={"needs": data.get("needs", [])},
            )
            print(f"  [LLM INTENT (Ollama)] → {result}", flush=True)
            return result
        except Exception as e:
            logger.warning("[Intent/LLM] Ollama parse failed: %s", e)

    # 2. Fast Fallback to Groq using GROQ_INTENT_MODEL
    try:
        from config import GROQ_API_KEY, GROQ_INTENT_MODEL
        if GROQ_API_KEY:
            from groq import Groq
            client = Groq(api_key=GROQ_API_KEY, timeout=10.0)
            model_name = GROQ_INTENT_MODEL or "llama-3.3-70b-versatile"
            res = client.chat.completions.create(
                model=model_name,
                messages=[
                    {"role": "system", "content": _LLM_SYSTEM},
                    {"role": "user", "content": text},
                ],
                temperature=0.1,
            )
            raw_json = res.choices[0].message.content or ""
            raw_json = re.sub(r"^```[a-z]*\n?", "", raw_json.strip())
            raw_json = re.sub(r"\n?```$", "", raw_json.strip())
            data = _json.loads(raw_json)
            result = IntentResult(
                intent=str(data.get("intent", "llm_chat")),
                targets=list(data.get("targets", [])),
                query=data.get("query") or None,
                raw=text,
                confidence=float(data.get("confidence", 0.85)),
                extra={"needs": data.get("needs", [])},
            )
            print(f"  [LLM INTENT (Groq)] → {result}", flush=True)
            return result
    except Exception as e:
        logger.warning("[Intent/LLM] Groq intent parse failed: %s", e)

    # 3. Final Fallback: treat as conversation
    return IntentResult(intent="llm_chat", raw=text, confidence=0.6)


# ── Public Parser ─────────────────────────────────────────────────────────────

class IntentParser:
    """
    Entry-point intent parser.

    parse(text)         → single IntentResult
    parse_multi(text)   → List[IntentResult]  (multi-command aware)
    """

    def __init__(self):
        pass

    def parse(self, text: str) -> IntentResult:
        """Parse a single command → IntentResult."""
        cleaned = _clean(text)
        logger.info("[Intent] cleaned=%r", cleaned)

        result = _rule_parse(cleaned, raw=text)
        if result is not None:
            logger.info("[Intent] rule-matched: %s", result)
            return result

        # Fallback to Ollama LLM for ambiguous inputs
        result = _llm_parse(cleaned)
        logger.info("[Intent] llm-matched: %s", result)
        return result

    def parse_multi(self, text: str) -> List[IntentResult]:
        """Split compound commands and parse each one."""
        parts = split_commands(text)
        if len(parts) <= 1:
            return [self.parse(text)]

        results = []
        for part in parts:
            r = self.parse(part)
            r.extra["part_of_compound"] = text
            results.append(r)
        logger.info("[Intent] multi-command: %d parts parsed", len(results))
        return results


__all__ = ["IntentParser", "IntentResult", "KNOWN_SITES", "KNOWN_APPS",
           "split_commands"]
