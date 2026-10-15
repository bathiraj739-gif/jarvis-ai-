"""
JARVIS Command Router
======================
Converts natural language into structured actions.

PRIORITY ORDER:
1. Instant PC actions (time, date, volume, apps, browser)
2. Browser automation (ChatGPT, YouTube, search)  
3. Multi-step goal execution (planned sequences)
4. Groq LLM fallback (general conversation)
"""

import logging
import re
from typing import Tuple, Optional

logger = logging.getLogger("JARVIS.Router")


# ─── Known websites ────────────────────────────────────────────────────────────
KNOWN_SITES = {
    "google": "https://google.com",
    "youtube": "https://youtube.com",
    "facebook": "https://facebook.com",
    "instagram": "https://instagram.com",
    "twitter": "https://twitter.com",
    "x": "https://x.com",
    "reddit": "https://reddit.com",
    "github": "https://github.com",
    "gmail": "https://mail.google.com",
    "whatsapp": "https://web.whatsapp.com",
    "netflix": "https://netflix.com",
    "chatgpt": "https://chatgpt.com",
    "chat gpt": "https://chatgpt.com",
    "amazon": "https://amazon.com",
    "flipkart": "https://flipkart.com",
    "linkedin": "https://linkedin.com",
    "stackoverflow": "https://stackoverflow.com",
    "stack overflow": "https://stackoverflow.com",
    "wikipedia": "https://wikipedia.org",
    "openai": "https://openai.com",
    "gemini": "https://gemini.google.com",
    "spotify": "https://open.spotify.com",
}

# ─── Known apps ────────────────────────────────────────────────────────────────
KNOWN_APPS = [
    "chrome", "edge", "firefox", "vscode", "vs code",
    "notepad", "calculator", "paint", "explorer", "file explorer",
    "task manager", "cmd", "terminal", "powershell",
    "xampp", "spotify", "word", "excel",
]


def route(text: str) -> Tuple[str, str, Optional[str]]:
    """
    Route a voice command to the correct handler.
    
    Returns: (category, action, arg)
      category: "pc", "browser", "llm"
      action:   specific function name
      arg:      optional argument string
    """
    t = text.lower().strip()
    t = re.sub(r"[,!?]", "", t)

    # ── TIME / DATE ─────────────────────────────────────────────────
    if any(x in t for x in ["what time", "current time", "tell me the time", "what's the time"]):
        return "pc", "time", None
    if any(x in t for x in ["what date", "today's date", "what day is it", "what is today"]):
        return "pc", "date", None

    # ── VOLUME ──────────────────────────────────────────────────────
    if any(x in t for x in ["volume up", "increase volume", "louder", "turn up"]):
        return "pc", "volume_up", None
    if any(x in t for x in ["volume down", "decrease volume", "quieter", "turn down"]):
        return "pc", "volume_down", None
    if any(x in t for x in ["mute", "silence", "quiet please"]):
        return "pc", "mute", None

    # ── SYSTEM ──────────────────────────────────────────────────────
    if "lock" in t and ("screen" in t or "computer" in t or "pc" in t):
        return "pc", "lock", None
    if "screenshot" in t or "take a screenshot" in t:
        return "pc", "screenshot", None

    # ── XAMPP ───────────────────────────────────────────────────────
    if "xampp" in t:
        if "apache" in t and ("start" in t or "run" in t or "launch" in t):
            return "pc", "start_apache", None
        if "apache" in t and "stop" in t:
            return "pc", "stop_apache", None
        if "mysql" in t and ("start" in t or "run" in t):
            return "pc", "start_mysql", None
        return "pc", "open_app", "xampp"

    # ── BROWSER CLOSE ───────────────────────────────────────────────
    if any(x in t for x in ["close browser", "close chrome", "close edge"]):
        return "browser", "close", None

    # ── CHATGPT SPECIAL ─────────────────────────────────────────────
    if "chatgpt" in t or "chat gpt" in t:
        # Type in ChatGPT
        for prefix in ["type in chatgpt", "say in chatgpt", "ask chatgpt"]:
            if prefix in t:
                query = t.replace(prefix, "").strip()
                if query:
                    return "browser", "type_chatgpt", query
        # Otherwise just open ChatGPT
        return "browser", "chatgpt", None

    # ── YOUTUBE ─────────────────────────────────────────────────────
    if "youtube" in t:
        for prefix in ["play on youtube", "search youtube for", "find on youtube",
                       "youtube search", "on youtube", "youtube"]:
            if prefix in t:
                query = t.replace(prefix, "").strip().strip(".,")
                if query and len(query) > 1:
                    return "browser", "youtube", query
        return "browser", "youtube", None

    # ── GOOGLE SEARCH ────────────────────────────────────────────────
    for prefix in ["search for", "google search for", "search google for",
                   "google for", "look up", "search"]:
        if t.startswith(prefix):
            query = t[len(prefix):].strip().strip(".,")
            if query:
                return "browser", "google", query

    # ── OPEN BROWSER (bare) ─────────────────────────────────────────
    if t in ["open browser", "launch browser", "open chrome", "launch chrome",
             "open edge", "launch edge"]:
        return "browser", "open_browser", "https://google.com"

    # ── OPEN KNOWN WEBSITE ──────────────────────────────────────────
    for prefix in ["open", "go to", "launch", "navigate to", "visit", "take me to"]:
        if t.startswith(prefix + " "):
            target = t[len(prefix):].strip().strip(".,")
            # Known sites
            for name, url in KNOWN_SITES.items():
                if name in target:
                    return "browser", "open_url", url
            # Known apps
            for app in KNOWN_APPS:
                if app in target:
                    return "pc", "open_app", app
            # URL pattern
            if "." in target and " " not in target:
                url = target if target.startswith("http") else f"https://{target}"
                return "browser", "open_url", url

    # ── TYPE IN BROWSER ─────────────────────────────────────────────
    for prefix in ["type", "write", "enter text", "input"]:
        if t.startswith(prefix + " "):
            text_to_type = t[len(prefix):].strip()
            return "browser", "type", text_to_type

    # ── SCROLL ──────────────────────────────────────────────────────
    if "scroll down" in t or "page down" in t:
        return "browser", "scroll", "down"
    if "scroll up" in t or "page up" in t:
        return "browser", "scroll", "up"

    # ── CLICK ───────────────────────────────────────────────────────
    for prefix in ["click on", "click"]:
        if prefix in t:
            target = t.replace(prefix, "").strip()
            if target:
                return "browser", "click", target

    # ── OPEN APP (fallback) ─────────────────────────────────────────
    for app in KNOWN_APPS:
        if f"open {app}" in t or f"launch {app}" in t or f"start {app}" in t:
            return "pc", "open_app", app

    # ── SHUTDOWN / RESTART ──────────────────────────────────────────
    if "shutdown" in t or "shut down" in t:
        return "pc", "shutdown", None
    if "restart" in t or "reboot" in t:
        return "pc", "restart", None

    # ── LLM FALLBACK ────────────────────────────────────────────────
    return "llm", "chat", text
