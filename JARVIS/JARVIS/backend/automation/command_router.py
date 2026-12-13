"""JARVIS Command Router & Intent Classifier.
Accurately categorizes user input into execution intents:
- OPEN_APPLICATION
- OPEN_WEBSITE
- CALCULATE
- SYSTEM_COMMAND
- GENERAL_CONVERSATION
- UNKNOWN_COMMAND
"""

import re
import enum
import logging
from dataclasses import dataclass, field
from typing import Optional, Dict, Any, List

from .app_registry import AppRegistry, get_app_registry
from .browser_controller import APPROVED_WEBSITES

logger = logging.getLogger("JARVIS.CommandRouter")


class CommandIntent(str, enum.Enum):
    OPEN_APPLICATION = "OPEN_APPLICATION"
    OPEN_WEBSITE = "OPEN_WEBSITE"
    CALCULATE = "CALCULATE"
    SYSTEM_COMMAND = "SYSTEM_COMMAND"
    GENERAL_CONVERSATION = "GENERAL_CONVERSATION"
    UNKNOWN_COMMAND = "UNKNOWN_COMMAND"


@dataclass
class ParsedCommand:
    intent: CommandIntent
    raw_command: str
    action: str
    target: Optional[str] = None
    query: Optional[str] = None
    confidence: float = 1.0
    extra: Dict[str, Any] = field(default_factory=dict)


# Common math trigger keywords
MATH_KEYWORDS = [
    r"\binto\b", r"\btimes\b", r"\bmultiplied\s+by\b", r"\bplus\b",
    r"\bdivided\s+by\b", r"\bover\b", r"\bminus\b", r"\bsubtracted\s+by\b",
    r"\b%\s*of\b", r"\bpercent\s+of\b", r"\bsquare\s+root\b", r"\bsqrt\b",
    r"\bpower\s+of\b", r"\bsquared\b", r"\bcubed\b",
]

# Spelled out numbers
WORD_NUMBERS = [
    "zero", "one", "two", "three", "four", "five", "six", "seven",
    "eight", "nine", "ten", "eleven", "twelve", "twenty", "thirty",
    "forty", "fifty", "hundred", "thousand"
]


class CommandRouter:
    """Routes natural language commands to dedicated handlers."""

    def __init__(self, registry: Optional[AppRegistry] = None):
        self.registry = registry or get_app_registry()

    def route(self, command: str) -> ParsedCommand:
        """Analyze command string and return structured ParsedCommand."""
        raw = command.strip()
        cleaned = raw.lower().strip("\"'“”‘’`").strip("?.!")
        cleaned = re.sub(r"\s+", " ", cleaned)

        # ── Strip conversational fillers & wake phrases
        fillers = [
            "can you please ", "could you please ", "please ",
            "can you ", "could you ", "would you ", "kindly ",
            "i will ", "i want to ", "i'd like to ", "i need to ",
            "jarvis ", "hey jarvis ", "ok jarvis ", "okay jarvis "
        ]
        for f in fillers:
            if cleaned.startswith(f):
                cleaned = cleaned[len(f):].strip()
                break

        for sfx in (" for me", " please", " now", " right now"):
            if cleaned.endswith(sfx):
                cleaned = cleaned[:-len(sfx)].strip()

        cleaned = re.sub(r"\b(?:open|launch|start|run)\s+the\s+", "open ", cleaned)

        # ── 1. MATHEMATICAL CALCULATION CHECK ────────────────────────────────
        if self._is_math_command(cleaned):
            return ParsedCommand(
                intent=CommandIntent.CALCULATE,
                raw_command=raw,
                action="calculate",
                query=raw,
                target="math_engine",
                confidence=1.0,
            )

        # ── 2. SYSTEM COMMAND CHECK ──────────────────────────────────────────
        sys_cmd = self._check_system_command(cleaned, raw)
        if sys_cmd:
            return sys_cmd

        # ── 3. WEBSITE VS APPLICATION DISCRIMINATION ─────────────────────────
        # Check explicit website opening
        site_cmd = self._check_website_command(cleaned, raw)
        if site_cmd:
            return site_cmd

        # Check explicit application opening
        app_cmd = self._check_app_command(cleaned, raw)
        if app_cmd:
            return app_cmd

        # ── 4. GENERAL CONVERSATION CHECK ────────────────────────────────────
        if self._is_conversational(cleaned):
            return ParsedCommand(
                intent=CommandIntent.GENERAL_CONVERSATION,
                raw_command=raw,
                action="conversation",
                query=raw,
                confidence=0.9,
            )

        # ── 5. UNKNOWN COMMAND ───────────────────────────────────────────────
        return ParsedCommand(
            intent=CommandIntent.UNKNOWN_COMMAND,
            raw_command=raw,
            action="unknown",
            query=raw,
            confidence=0.5,
        )

    def _is_math_command(self, text: str) -> bool:
        """Determine if text represents a mathematical question."""
        # e.g. "what is 12 times 8", "calculate 25% of 400", "2 into 7"
        has_math_kw = any(re.search(kw, text) for kw in MATH_KEYWORDS)
        has_digit = any(char.isdigit() for char in text)
        has_word_num = any(re.search(rf"\b{wn}\b", text) for wn in WORD_NUMBERS)

        if has_math_kw and (has_digit or has_word_num):
            return True

        if re.search(r"^\s*[-+]?[0-9.]+\s*[-+*/%^]\s*[-+]?[0-9.]+", text):
            return True

        if re.search(r"\b(?:calculate|compute|solve|evaluate)\b", text):
            return True

        return False

    def _check_system_command(self, text: str, raw: str) -> Optional[ParsedCommand]:
        """Detect system volume, status, lock, screenshot commands."""
        # Volume: "set volume to 30%", "lower the volume to 30%", "volume to 30%"
        vol_match = re.search(r"(?:set|turn|change|adjust|lower|raise|bring)?\s*(?:the\s+)?volume\s+(?:to\s+|at\s+)?(\d{1,3})\s*%?", text)
        if vol_match:
            pct = vol_match.group(1)
            return ParsedCommand(
                intent=CommandIntent.SYSTEM_COMMAND,
                raw_command=raw,
                action="set_volume",
                target=pct,
                query=pct,
                confidence=1.0,
            )

        if any(x in text for x in ["volume up", "increase volume", "louder", "turn up volume"]):
            return ParsedCommand(
                intent=CommandIntent.SYSTEM_COMMAND,
                raw_command=raw,
                action="volume_up",
                confidence=1.0,
            )

        if any(x in text for x in ["volume down", "decrease volume", "quieter", "lower volume", "turn down volume"]):
            return ParsedCommand(
                intent=CommandIntent.SYSTEM_COMMAND,
                raw_command=raw,
                action="volume_down",
                confidence=1.0,
            )

        if any(x in text for x in ["mute", "unmute", "silence audio"]):
            return ParsedCommand(
                intent=CommandIntent.SYSTEM_COMMAND,
                raw_command=raw,
                action="mute",
                confidence=1.0,
            )

        if any(x in text for x in ["system status", "system info", "cpu usage", "memory usage"]):
            return ParsedCommand(
                intent=CommandIntent.SYSTEM_COMMAND,
                raw_command=raw,
                action="system_status",
                confidence=1.0,
            )

        if any(x in text for x in ["lock screen", "lock pc", "lock computer", "lock laptop"]):
            return ParsedCommand(
                intent=CommandIntent.SYSTEM_COMMAND,
                raw_command=raw,
                action="lock_screen",
                confidence=1.0,
            )

        if any(x in text for x in ["take screenshot", "capture screen", "screenshot"]):
            return ParsedCommand(
                intent=CommandIntent.SYSTEM_COMMAND,
                raw_command=raw,
                action="take_screenshot",
                confidence=1.0,
            )

        return None

    def _check_website_command(self, text: str, raw: str) -> Optional[ParsedCommand]:
        """Detect approved website commands (YouTube, Google, Gmail, Instagram, etc.)."""
        # Guard: Never interpret chrome application commands as websites
        if any(c in text for c in ("chrome", "chorem", "crome", "google chrome")):
            return None

        open_verbs = ("open", "go to", "launch", "visit", "navigate to", "start", "bring up")
        
        target = text
        is_open_cmd = False
        for verb in open_verbs:
            if text == verb or text.startswith(verb + " "):
                target = text[len(verb):].strip()
                is_open_cmd = True
                break

        # Check explicit approved website list
        for site_key, url in APPROVED_WEBSITES.items():
            # Special case: "Open WhatsApp" is categorized as OPEN_APPLICATION (with desktop app or web fallback)
            if site_key == "whatsapp" and target == "whatsapp":
                continue

            if target == site_key or (is_open_cmd and site_key in target.split()):
                display_name = site_key.title()
                if site_key == "youtube": display_name = "YouTube"
                elif site_key == "chatgpt": display_name = "ChatGPT"
                elif site_key == "github": display_name = "GitHub"
                elif site_key == "linkedin": display_name = "LinkedIn"
                elif site_key == "gmail": display_name = "Gmail"

                return ParsedCommand(
                    intent=CommandIntent.OPEN_WEBSITE,
                    raw_command=raw,
                    action="open_website",
                    target=display_name,
                    extra={"url": url},
                    confidence=1.0,
                )

        # Check if URL
        if "." in target and " " not in target and is_open_cmd:
            url = target if target.startswith("http") else f"https://{target}"
            return ParsedCommand(
                intent=CommandIntent.OPEN_WEBSITE,
                raw_command=raw,
                action="open_website",
                target=target,
                extra={"url": url},
                confidence=0.95,
            )

        # Explicit search commands
        for pfx in ("search for ", "google search for ", "search google for ", "search "):
            if text.startswith(pfx):
                query = text[len(pfx):].strip()
                return ParsedCommand(
                    intent=CommandIntent.OPEN_WEBSITE,
                    raw_command=raw,
                    action="search_web",
                    target="Google",
                    query=query,
                    confidence=1.0,
                )

        return None

    def _check_app_command(self, text: str, raw: str) -> Optional[ParsedCommand]:
        """Detect applications (Chrome, Calculator, Photos, Notepad, File Explorer, WhatsApp, Settings, etc.)."""
        # Fast path for Chrome variants
        if any(c in text for c in ("chrome", "chorem", "crome")):
            return ParsedCommand(
                intent=CommandIntent.OPEN_APPLICATION,
                raw_command=raw,
                action="open_application",
                target="Google Chrome",
                confidence=1.0,
            )

        open_verbs = ("open", "launch", "start", "run", "bring up", "show me")
        
        target = text
        is_open_action = False
        for verb in open_verbs:
            if text == verb or text.startswith(verb + " "):
                target = text[len(verb):].strip()
                is_open_action = True
                break

        profile = self.registry.resolve_app(target)
        if profile:
            display_name = profile.get("display_name", target.title())
            return ParsedCommand(
                intent=CommandIntent.OPEN_APPLICATION,
                raw_command=raw,
                action="open_application",
                target=display_name,
                extra={"app_profile": profile},
                confidence=1.0,
            )

        if is_open_action and len(target) > 1:
            return ParsedCommand(
                intent=CommandIntent.OPEN_APPLICATION,
                raw_command=raw,
                action="open_application",
                target=target.title(),
                confidence=0.8,
            )

        return None

    def _is_conversational(self, text: str) -> bool:
        """Check if command is a friendly or casual conversational phrase."""
        greetings = [
            "hello", "hi", "hey", "yo", "good morning", "good afternoon",
            "good evening", "how are you", "who are you", "what is your name",
            "tell me a joke", "thank you", "thanks", "good job", "nice"
        ]
        return any(text == g or text.startswith(g + " ") for g in greetings)


_GLOBAL_ROUTER: Optional[CommandRouter] = None

def get_command_router() -> CommandRouter:
    global _GLOBAL_ROUTER
    if _GLOBAL_ROUTER is None:
        _GLOBAL_ROUTER = CommandRouter()
    return _GLOBAL_ROUTER
