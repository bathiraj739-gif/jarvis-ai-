"""
JARVIS Action Executor  (Phase 2 — Intelligence)
=================================================
Changes from Phase 1:
  • Added handlers for ALL intents known to BrainOrchestrator
  • Fixed missing: notepad_write, scroll_up, scroll_down (was broken placeholder),
    youtube_search, list_alarms, type_chatgpt, xampp_stop_apache, xampp_start_mysql
  • Removed double-print: TTS.run() already prints; executor no longer re-prints
  • weather fallback: "my location" → sensible error instead of silent 404
  • Fuzzy note/messaging operators use intent.extra cleanly
"""

import logging
import os
import re
import subprocess
import time
import webbrowser
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Callable, Dict, Optional, List

from intent_parser import IntentResult, KNOWN_SITES
from device_manager import DeviceManager
from memory import Memory, Contact, Note

logger = logging.getLogger("JARVIS.Executor")

OWNER = "Dhayalan"


class ActionExecutor:
    """
    Connects parsed intents to real-world actions via DeviceManager and Memory.
    """

    def __init__(
        self,
        device_manager: DeviceManager,
        memory: Memory,
        llm_fn: Optional[Callable[[str], str]] = None,
        scheduler=None,
        personality=None,
    ):
        self.dm    = device_manager
        self.mem   = memory
        self._llm  = llm_fn
        self._sched = scheduler
        self._pers  = personality

    def execute(self, intent: IntentResult) -> str:
        """Entry point for execution."""
        logger.info("[Executor Stage c] Dispatching step %r (intent=%s, targets=%s, query=%r)",
                    intent.raw, intent.intent, intent.targets, intent.query)
        print(f"\n  [COMMAND RECEIVED] {intent}", flush=True)
        t0 = time.perf_counter()

        try:
            result = self._dispatch(intent)
            logger.info("[Executor Stage d] Step %r finished successfully. Return value: %r",
                        intent.raw, result)
        except Exception as exc:
            result = f"I encountered an error executing '{intent.intent}', Sir: {exc}"
            logger.error("[Executor Stage d] Step %r failed with exception: %s",
                         intent.raw, exc, exc_info=True)
            self.mem.log(intent.intent, intent.raw, str(exc), False)
            ms = int((time.perf_counter() - t0) * 1000)
            print(f"  [ACTION FAILED] in {ms}ms: {exc}", flush=True)
            return result

        # Persist to memory log
        self.mem.log(intent.intent, intent.raw, result or "", True)
        ms = int((time.perf_counter() - t0) * 1000)
        print(f"  [ACTION EXECUTED] in {ms}ms: {result!r}", flush=True)
        return result

    def _dispatch(self, intent: IntentResult) -> str:  # noqa: C901
        i   = intent.intent
        q   = intent.query or ""
        raw = intent.raw

        # ── DEBUG: Log every dispatch ─────────────────────────────────────────
        logger.info("[Executor] DISPATCH intent=%s targets=%s query=%r", i, intent.targets, q)
        print(f"  [DISPATCH] intent={i} targets={intent.targets} query={q!r}", flush=True)

        # ── STOP ──────────────────────────────────────────────────────────────
        if i == "stop":
            return "__STOP__"

        # ── TIME / DATE ────────────────────────────────────────────────────────
        if i == "get_time":
            return datetime.now().strftime("The time is %I:%M %p, Sir.")
        if i == "get_date":
            return datetime.now().strftime("Today is %A, %B %d, %Y.")

        # ── SYSTEM STATUS / INFO ───────────────────────────────────────────────
        if i == "system_status":
            return f"System status check complete.\n{self.dm.status_all()}\nMemory: SQLite DB OK."
        if i == "system_info":
            import psutil
            cpu = psutil.cpu_percent(interval=0.3)
            ram = psutil.virtual_memory().percent
            return f"System check complete, Sir. CPU is at {cpu:.1f}% and RAM is at {ram:.1f}%."

        # ── PERSONALITY ────────────────────────────────────────────────────────
        if i == "switch_personality":
            if not self._pers:
                return "Personality core is offline."
            mode = intent.targets[0] if intent.targets else "professional"
            self._pers.mode = mode
            return f"Switched to {mode} mode, Sir."
        if i == "look_check":
            if self._pers and self._pers.mode == "strict":
                return "Focus on your work instead of asking for compliments, Sir."
            return "You look ready to conquer the day, Sir."

        # ── VOLUME ─────────────────────────────────────────────────────────────
        if i == "set_volume":
            logger.info("[Executor Stage c] Tool called: dm.laptop.set_volume")
            target = intent.targets[0] if intent.targets else (intent.query or "50")
            try:
                cleaned = re.sub(r"[^\d.]", "", target)
                pct = float(cleaned) if cleaned else 50.0
                return self.dm.laptop.set_volume(pct)
            except Exception as e:
                return f"Could not set volume: {e}"
        if i == "volume_up":
            logger.info("[Executor Stage c] Tool called: dm.laptop.volume_up")
            return self.dm.laptop.volume_up()
        if i == "volume_down":
            logger.info("[Executor Stage c] Tool called: dm.laptop.volume_down")
            return self.dm.laptop.volume_down()
        if i == "mute":
            logger.info("[Executor Stage c] Tool called: dm.laptop.mute")
            return self.dm.laptop.mute()

        # ── SCREEN CONTROL ─────────────────────────────────────────────────────
        if i == "take_screenshot": return self.dm.laptop.screenshot()
        if i == "lock_screen":     return self.dm.laptop.lock()

        # ── SCROLL ────────────────────────────────────────────────────────────
        if i == "scroll_down":
            try:
                import pyautogui
                pyautogui.scroll(-5)
                return "Scrolled down, Sir."
            except Exception:
                return self.dm.browser.type_text("pagedown", press_enter=False)
        if i == "scroll_up":
            try:
                import pyautogui
                pyautogui.scroll(5)
                return "Scrolled up, Sir."
            except Exception:
                return self.dm.browser.type_text("pageup", press_enter=False)

        # ── CLICK ─────────────────────────────────────────────────────────────
        if i == "click":
            try:
                import pyautogui
                # Locate by text label — best effort
                location = pyautogui.locateOnScreen(q) if q else None
                if location:
                    pyautogui.click(location)
                    return f"Clicked on '{q}', Sir."
                return f"I couldn't find '{q}' on screen, Sir."
            except Exception as e:
                return f"Click failed: {e}"

        # ── BROWSER / DESKTOP APPS ─────────────────────────────────────────────
        if i == "open_app":
            if not intent.targets:
                return "Which app, Sir?"
            raw_app_name = intent.targets[0]
            from automation.app_control import resolve_app_name
            canonical = resolve_app_name(raw_app_name, cutoff=0.6)
            if not canonical:
                logger.warning("[Executor Stage c] App not recognized: %r", raw_app_name)
                return f"Which app did you mean, Sir? I didn't recognize '{raw_app_name}'."
            logger.info("[Executor Stage c] Tool called: dm.laptop.launch_app(name=%r)", canonical)
            result = self.dm.laptop.launch_app(canonical)
            return result

        if i == "open_url":
            url = intent.extra.get("url") or (intent.targets[0] if intent.targets else "")
            if not url:
                return "I don't have a URL for that, Sir."
            # If target is a known site name, resolve to full URL
            if url in KNOWN_SITES:
                url = KNOWN_SITES[url]
            # If not a full URL yet, add https
            if not url.startswith("http"):
                url = "https://" + url
            logger.info("[Executor Stage c] Tool called: dm.browser.open(url=%r)", url)
            return self.dm.browser.open(url)

        if i == "close_browser":
            logger.info("[Executor Stage c] Tool called: dm.browser.close")
            return self.dm.browser.close()

        if i == "search_web":
            if not q:
                return "What should I search for, Sir?"
            logger.info("[Executor Stage c] Tool called: dm.browser.search_google(query=%r)", q)
            return self.dm.browser.search_google(q)

        if i == "youtube_play":
            return self.dm.browser.play_youtube(q or "top songs 2025")

        if i == "youtube_search":
            song = q or intent.query or "top songs"
            logger.info("[Executor Stage c] Tool called: dm.browser.youtube_search(query=%r)", song)
            return self.dm.browser.youtube_search(song)

        # ── NOTEPAD ───────────────────────────────────────────────────────────
        if i == "open_app" and intent.targets and "notepad" in intent.targets[0]:
            return self.dm.laptop.launch_app("notepad")

        if i == "notepad_write":
            text_to_type = q or raw
            try:
                # Open notepad
                subprocess.Popen(["notepad.exe"])
                time.sleep(1.2)
                import pyautogui
                pyautogui.typewrite(text_to_type, interval=0.04)
                return f"Opened Notepad and typed your note, Sir."
            except Exception as e:
                return f"Couldn't write to Notepad: {e}"

        # ── TYPE TEXT ─────────────────────────────────────────────────────────
        if i == "type_text":
            if not q:
                return "What should I type, Sir?"
            try:
                import pyautogui
                pyautogui.typewrite(q, interval=0.04)
                return f"Typed: {q}"
            except Exception as e:
                return f"Typing failed: {e}"

        # ── CHATGPT TYPE ──────────────────────────────────────────────────────
        if i == "type_chatgpt":
            msg = q or raw
            try:
                # Open ChatGPT if not already open
                self.dm.browser.open("https://chatgpt.com")
                time.sleep(2.5)
                import pyautogui
                pyautogui.hotkey("ctrl", "l")   # focus address bar
                time.sleep(0.3)
                pyautogui.click()               # click page to focus
                time.sleep(0.5)
                pyautogui.typewrite(msg, interval=0.05)
                pyautogui.press("enter")
                return f"Typed and sent to ChatGPT: '{msg}', Sir."
            except Exception as e:
                return f"ChatGPT type failed: {e}"

        # ── PHONES / MESSAGING ────────────────────────────────────────────────
        if i in ["send_message", "send_whatsapp"]:
            return self._handle_messaging(intent, platform="whatsapp")
        if i == "send_telegram":
            return self._handle_messaging(intent, platform="telegram")
        if i == "make_call":
            target = (intent.targets[0] if intent.targets else q).strip()
            if not target:
                return "Who should I call, Sir?"
            contact = self.mem.long.find_contact(target)
            phone = contact.phone if contact else target
            return self.dm.phone.make_call(phone)

        # ── NOTES ─────────────────────────────────────────────────────────────
        if i == "create_note":
            note_body = q or raw
            note = Note(
                body=note_body,
                title=f"Note {datetime.now().strftime('%Y-%m-%d %H:%M')}",
            )
            self.mem.long.add_note(note)
            return "Note saved to your digital brain, Sir."

        if i == "read_notes":
            notes = self.mem.long.search_notes(q)
            if not notes:
                return "I couldn't find any relevant notes, Sir."
            return "Latest notes: " + " | ".join([n.body for n in notes[:3]])

        # ── SCHEDULER ─────────────────────────────────────────────────────────
        if i == "set_alarm":
            if not self._sched:
                return "Scheduler is offline, Sir."
            alarm_time = self._parse_time(q or raw)
            reminder_text = self._extract_reminder_text(raw)
            if reminder_text:
                return self._sched.add_reminder(reminder_text, alarm_time)
            return self._sched.add_alarm(self._extract_alarm_label(raw), alarm_time)

        if i == "list_alarms":
            if not self._sched:
                return "Scheduler is offline, Sir."
            try:
                alarms = self._sched.list_alarms()
                if not alarms:
                    return "No alarms set, Sir."
                lines = [f"• {a}" for a in alarms]
                return "Your current alarms:\n" + "\n".join(lines)
            except Exception:
                return "I couldn't retrieve your alarms, Sir."

        # ── OPEN FOLDER ───────────────────────────────────────────────────────
        if i == "open_folder":
            folder = q or (intent.targets[0] if intent.targets else "Downloads")
            path = self._resolve_folder(folder)
            return self.dm.laptop.open_file(path)

        # ── XAMPP ──────────────────────────────────────────────────────────────
        if i == "xampp_start_apache":
            return self._run_xampp("start", "apache")
        if i == "xampp_stop_apache":
            return self._run_xampp("stop", "apache")
        if i == "xampp_start_mysql":
            return self._run_xampp("start", "mysql")

        # ── SYSTEM POWER ──────────────────────────────────────────────────────
        if i == "shutdown_pc":
            try:
                subprocess.run(["shutdown", "/s", "/t", "30"], check=True)
                return "Shutting down in 30 seconds, Sir. Run 'shutdown /a' to cancel."
            except Exception as e:
                return f"Shutdown command failed: {e}"

        if i == "restart_pc":
            try:
                subprocess.run(["shutdown", "/r", "/t", "30"], check=True)
                return "Restarting in 30 seconds, Sir. Run 'shutdown /a' to cancel."
            except Exception as e:
                return f"Restart command failed: {e}"

        # ── WEATHER / NEWS ─────────────────────────────────────────────────────
        if i == "get_weather":
            city = (intent.targets[0] if intent.targets else "").strip()
            if not city:
                return "Which city's weather would you like, Sir?"
            return self._get_weather(city)

        if i == "get_news":
            return self._get_news()

        # ── LLM CHAT (should not normally reach here — Brain handles it) ──────
        if i == "llm_chat" and self._llm:
            return self._llm(raw)

        # ── UNKNOWN INTENT FALLBACK ───────────────────────────────────────────
        logger.warning("[Executor] Unknown intent: %s — no handler matched.", i)
        print(f"  [WARN] No handler for intent: {i}", flush=True)
        return f"I don't have a handler for '{i}' yet, Sir. I'll learn soon."

    # ══════════════════════════════════════════════════════════════════════════
    # Helpers
    # ══════════════════════════════════════════════════════════════════════════

    def _handle_messaging(self, intent: IntentResult, platform: str) -> str:
        if not self.dm.phone_available():
            return "Phone is not connected via ADB, Sir."
        target = (intent.targets[0] if intent.targets else "").strip()
        msg    = intent.query or ""
        if not target:
            return "Who should I send the message to, Sir?"
        if not msg:
            return "What would you like to say?"
        contact = self.mem.long.find_contact(target)
        if contact:
            if platform == "whatsapp":
                return self.dm.phone.send_whatsapp(contact.name, msg,
                                                   contact.whatsapp or contact.phone)
            else:
                return self.dm.phone.send_telegram(contact.name, msg)
        return f"I couldn't find '{target}' in your contacts, Sir. Provide a phone number to continue."

    def _parse_time(self, text: str) -> datetime:
        """Extract a future datetime from a natural-language alarm description."""
        now = datetime.now()
        m = re.search(r"in\s+(\d+)\s+minute", text.lower())
        if m:
            return now + timedelta(minutes=int(m.group(1)))
        m = re.search(r"in\s+(\d+)\s+hour", text.lower())
        if m:
            return now + timedelta(hours=int(m.group(1)))
        m = re.search(r"at\s+(\d{1,2})(?::(\d{2}))?\s*(am|pm)?", text.lower())
        if m:
            hr  = int(m.group(1))
            mn  = int(m.group(2) or 0)
            apm = m.group(3) or ""
            if apm == "pm" and hr != 12: hr += 12
            if apm == "am" and hr == 12: hr = 0
            target = now.replace(hour=hr, minute=mn, second=0, microsecond=0)
            if target < now:
                target += timedelta(days=1)
            return target
        return now + timedelta(minutes=5)  # Default: 5 min

    def _extract_alarm_label(self, text: str) -> str:
        cleaned = text.strip().rstrip(".")
        if not cleaned:
            return "Alarm"
        for prefix in ("set alarm", "set an alarm", "alarm for", "alarm at", "wake me"):
            if cleaned.lower().startswith(prefix):
                return cleaned
        return cleaned

    def _extract_reminder_text(self, text: str) -> str:
        lowered = text.lower().strip()
        reminder_prefixes = (
            "remind me to ",
            "remind me ",
            "set a reminder to ",
            "set reminder to ",
            "set a reminder ",
            "set reminder ",
            "reminder for ",
        )
        for prefix in reminder_prefixes:
            if lowered.startswith(prefix):
                reminder = text[len(prefix):].strip().rstrip(".")
                reminder = re.sub(
                    r"\s+(?:at\s+\d{1,2}(?::\d{2})?\s*(?:am|pm)?|in\s+\d+\s+(?:minute|minutes|hour|hours))$",
                    "",
                    reminder,
                    flags=re.IGNORECASE,
                ).strip()
                return reminder or "Reminder"
        return ""

    def _get_weather(self, city: str) -> str:
        key = os.environ.get("OPENWEATHER_API_KEY", "")
        if not key or key.startswith("your_"):
            return "Sir, I need an OpenWeather API key. Please add OPENWEATHER_API_KEY to your .env file."
        try:
            import requests
            url = (f"http://api.openweathermap.org/data/2.5/weather"
                   f"?q={city}&appid={key}&units=metric")
            r = requests.get(url, timeout=5).json()
            if r.get("cod") != 200:
                return f"I couldn't find weather data for '{city}', Sir."
            temp = r["main"]["temp"]
            desc = r["weather"][0]["description"]
            feels = r["main"]["feels_like"]
            return (f"In {city}: {temp:.1f}°C, {desc}. Feels like {feels:.1f}°C, Sir.")
        except Exception:
            return "Weather retrieval failed due to a network issue, Sir."

    def _get_news(self) -> str:
        logger.info("[Executor Stage c] Tool called: dm.browser.open('https://news.google.com')")
        return self.dm.browser.open("https://news.google.com")

    def _resolve_folder(self, folder: str) -> str:
        f    = folder.lower()
        home = Path.home()
        if "download" in f: return str(home / "Downloads")
        if "document" in f: return str(home / "Documents")
        if "desktop"  in f: return str(home / "Desktop")
        if "picture"  in f: return str(home / "Pictures")
        if "music"    in f: return str(home / "Music")
        if "video"    in f: return str(home / "Videos")
        return str(home)

    def _run_xampp(self, action: str, service: str) -> str:
        """Start or stop an XAMPP service (apache / mysql)."""
        xampp_dirs = [
            Path(r"C:\xampp"),
            Path(r"C:\XAMPP"),
            Path(r"D:\xampp"),
        ]
        xampp_root = None
        for d in xampp_dirs:
            if d.exists():
                xampp_root = d
                break
        if not xampp_root:
            return "XAMPP installation not found, Sir."
        ctl = xampp_root / "xampp_start.exe" if action == "start" else xampp_root / "xampp_stop.exe"
        # Use xampp-control or direct service executables
        apache_exe = xampp_root / "apache" / "bin" / "httpd.exe"
        mysql_bin  = xampp_root / "mysql" / "bin" / "mysqld.exe"
        try:
            if service == "apache":
                if action == "start":
                    subprocess.Popen([str(apache_exe), "-k", "start"])
                    return "Apache started, Sir."
                else:
                    subprocess.Popen([str(apache_exe), "-k", "stop"])
                    return "Apache stopped, Sir."
            elif service == "mysql":
                subprocess.Popen([str(mysql_bin), "--defaults-file",
                                  str(xampp_root / "mysql" / "bin" / "my.ini")])
                return "MySQL started, Sir."
        except Exception as e:
            return f"XAMPP {action} {service} failed: {e}"
        return f"XAMPP {service} {action} complete, Sir."
