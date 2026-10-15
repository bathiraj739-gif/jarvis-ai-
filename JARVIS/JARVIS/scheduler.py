"""
JARVIS Scheduler — Background autonomy engine
==============================================
Handles:
  - One-shot alarms / reminders  (set dynamically)
  - Cron-style recurring routines (stored in DB via memory.py)
  - Proactive nudges at configured times
  - Wake-up call with motivational message

Design:
  A single daemon thread (`SchedulerThread`) polls every 30 seconds.
  One-shot jobs use a min-heap (heapq) for O(log n) next-fire lookup.
  Cron jobs use dateutil.relativedelta to compute next fire time from expr.

Author: JARVIS Core
"""

from __future__ import annotations

import heapq
import logging
import threading
import time
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any, Callable, Dict, List, Optional

logger = logging.getLogger("JARVIS.Scheduler")

# ─── Simple cron helper (no external dep) ────────────────────────────────────

def _next_fire(cron_expr: str, after: Optional[datetime] = None) -> datetime:
    """
    Compute next fire time for a basic 5-field cron expression.
    Field order: minute hour day_of_month month day_of_week
    Supports: *, exact numbers.  No ranges or step yet (kept simple).
    """
    if after is None:
        after = datetime.now()

    parts = cron_expr.strip().split()
    if len(parts) != 5:
        raise ValueError(f"Invalid cron: {cron_expr!r} (need 5 fields)")

    m_expr, h_expr, dom_expr, mon_expr, dow_expr = parts

    def _matches(val: int, expr: str) -> bool:
        if expr == "*":
            return True
        if "," in expr:
            return val in [int(x) for x in expr.split(",")]
        if "-" in expr:
            lo, hi = expr.split("-")
            return int(lo) <= val <= int(hi)
        if "/" in expr:
            _, step = expr.split("/")
            return val % int(step) == 0
        return val == int(expr)

    # Brute-force search up to 1 year forward (minute-resolution)
    candidate = after.replace(second=0, microsecond=0) + timedelta(minutes=1)
    for _ in range(525_600):   # minutes in a year
        if (
            _matches(candidate.minute, m_expr)
            and _matches(candidate.hour, h_expr)
            and _matches(candidate.day, dom_expr)
            and _matches(candidate.month, mon_expr)
            and _matches(candidate.weekday(), dow_expr)
        ):
            return candidate
        candidate += timedelta(minutes=1)

    raise RuntimeError(f"Cannot compute next fire for cron: {cron_expr!r}")


# ─── Job dataclasses ──────────────────────────────────────────────────────────

@dataclass(order=True)
class OneShot:
    fire_at:   float       = field(compare=True)
    label:     str         = field(compare=False)
    action_fn: Callable    = field(compare=False)
    args:      tuple       = field(default_factory=tuple, compare=False)


@dataclass
class CronJob:
    name:       str
    cron_expr:  str
    action_fn:  Callable
    args:       tuple      = field(default_factory=tuple)
    next_fire:  float      = 0.0
    enabled:    bool       = True


# ─── MOTD / proactive messages ────────────────────────────────────────────────

_MORNING_LINES = [
    "Rise and shine, Sir. The world doesn't wait for late starters.",
    "Good morning. Let's make today count.",
    "4 AM. The hour of champions. Time to get to work, Sir.",
    "You said you wanted this, Sir. Get up.",
    "Morning. Coffee later, discipline now.",
]

_NUDGE_LINES = [
    "Just checking in, Sir. Stay on track.",
    "Don't forget your goals. You're making progress.",
    "A quick reminder — the grind doesn't stop.",
]

import random

def _morning_message() -> str:
    return random.choice(_MORNING_LINES)

def _nudge_message() -> str:
    return random.choice(_NUDGE_LINES)


# ─── Scheduler ───────────────────────────────────────────────────────────────

class Scheduler:
    """
    Main scheduler. Inject a `speak_fn(text)` for TTS output and an optional
    `executor` (ActionExecutor) for routine execution.
    """

    def __init__(
        self,
        speak_fn: Callable[[str], None],
        executor=None,
        poll_interval: float = 20.0,
    ) -> None:
        self._speak  = speak_fn
        self._exec   = executor
        self._poll   = poll_interval

        self._heap:  List[OneShot]  = []    # min-heap by fire_at
        self._crons: List[CronJob]  = []
        self._lock  = threading.Lock()

        self._thread = threading.Thread(
            target=self._run, daemon=True, name="JARVIS-Scheduler"
        )

    def start(self) -> None:
        """Start the background scheduler thread."""
        self._thread.start()
        logger.info("[Scheduler] Started (poll=%.0fs)", self._poll)

    def set_executor(self, executor) -> None:
        """Attach the executor after both components have booted."""
        self._exec = executor

    # ── Public API ────────────────────────────────────────────────────────────

    def add_alarm(self, label: str, when: datetime, speak: bool = True) -> str:
        """Register a one-shot alarm that speaks `label` at `when`."""
        def _fire():
            try:
                import winsound
                winsound.Beep(1000, 600)
            except Exception:
                pass
            self._speak(f"Alarm! {label}")

        self._add_oneshot(fire_at=when.timestamp(), label=label, fn=_fire)
        diff  = when - datetime.now()
        total = int(diff.total_seconds())
        if total < 60:
            return f"Alarm set for {total} seconds from now: {label}"
        return f"Alarm set for {int(total/60)} minutes from now: {label}"

    def add_reminder(self, text: str, when: datetime) -> str:
        """Reminder: JARVIS speaks text at given time."""
        def _fire():
            self._speak(f"Reminder, Sir: {text}")

        self._add_oneshot(fire_at=when.timestamp(), label=text, fn=_fire)
        diff = when - datetime.now()
        mins = int(diff.total_seconds() / 60)
        return f"Reminder set for {mins} minutes from now." if mins > 0 else \
               f"Reminder set for {int(diff.total_seconds())} seconds from now."

    def add_cron(
        self, name: str, cron_expr: str, fn: Callable, args: tuple = ()
    ) -> None:
        """Add a recurring cron job."""
        job = CronJob(name=name, cron_expr=cron_expr, action_fn=fn, args=args)
        job.next_fire = _next_fire(cron_expr).timestamp()
        with self._lock:
            # Remove existing job with same name
            self._crons = [c for c in self._crons if c.name != name]
            self._crons.append(job)
        logger.info("[Scheduler] Cron %r registered: %s", name, cron_expr)

    def load_routines_from_db(self, memory) -> None:
        """Load Routine records from DB and register as cron jobs."""
        try:
            routines = memory.long.get_routines(enabled_only=True)
            for r in routines:
                def _make_fn(action_dict):
                    def _fire():
                        if self._exec:
                            from intent_parser import IntentResult
                            intent = IntentResult(**action_dict)
                            self._exec.execute(intent)
                        else:
                            logger.warning("[Scheduler] No executor for routine.")
                    return _fire
                self.add_cron(r.name, r.cron_expr, _make_fn(r.action))
            logger.info("[Scheduler] Loaded %d routines from DB.", len(routines))
        except Exception as exc:
            logger.error("[Scheduler] DB routine load failed: %s", exc)

    def setup_defaults(self, wake_time: str = "04:00") -> None:
        """
        Register built-in daily routines:
          - Wake-up alarm at configured time
          - Mid-day nudge at 12:00
          - Evening check-in at 18:00
        """
        h, m = (int(x) for x in wake_time.split(":"))

        # Morning wake-up
        self.add_cron(
            "morning_wakeup",
            f"{m} {h} * * *",      # e.g. "0 4 * * *"
            lambda: self._speak(_morning_message()),
        )

        # Mid-day nudge
        self.add_cron(
            "midday_nudge",
            "0 12 * * *",
            lambda: self._speak(_nudge_message()),
        )

        # Evening check-in
        self.add_cron(
            "evening_check",
            "0 18 * * *",
            lambda: self._speak(
                "Good evening Sir. How did the day go? "
                "Tell me what you accomplished."
            ),
        )

        logger.info("[Scheduler] Default routines registered (wake=%s).", wake_time)

    def list_upcoming(self, n: int = 5) -> List[Dict]:
        """Return next n one-shot jobs."""
        with self._lock:
            snapshot = sorted(self._heap)[:n]
        return [
            {"label": j.label, "fire_at": datetime.fromtimestamp(j.fire_at).isoformat()}
            for j in snapshot
        ]

    def list_alarms(self, n: int = 20) -> List[str]:
        """Return a user-friendly summary of upcoming one-shot alarms/reminders."""
        with self._lock:
            snapshot = sorted(self._heap)[:n]
        return [
            f"{datetime.fromtimestamp(job.fire_at).strftime('%Y-%m-%d %I:%M %p')} - {job.label}"
            for job in snapshot
        ]

    # ── Internal ────────────────────────────────────────────────────────────--

    def _add_oneshot(self, fire_at: float, label: str, fn: Callable) -> None:
        job = OneShot(fire_at=fire_at, label=label, action_fn=fn)
        with self._lock:
            heapq.heappush(self._heap, job)
        logger.info(
            "[Scheduler] OneShot %r at %s",
            label, datetime.fromtimestamp(fire_at).strftime("%H:%M:%S"),
        )

    def _run(self) -> None:
        """Main scheduler loop — runs in daemon thread."""
        while True:
            try:
                self._tick()
            except Exception as exc:
                logger.error("[Scheduler] Tick error: %s", exc, exc_info=True)
            time.sleep(self._poll)

    def _tick(self) -> None:
        now = time.time()

        # ── Fire due one-shots ────────────────────────────────────────────────
        with self._lock:
            while self._heap and self._heap[0].fire_at <= now:
                job = heapq.heappop(self._heap)
                logger.info("[Scheduler] Firing one-shot: %r", job.label)
                threading.Thread(
                    target=job.action_fn, args=job.args, daemon=True
                ).start()

        # ── Fire due cron jobs ────────────────────────────────────────────────
        with self._lock:
            crons_snapshot = list(self._crons)

        for job in crons_snapshot:
            if not job.enabled:
                continue
            if job.next_fire <= now:
                logger.info("[Scheduler] Firing cron: %r", job.name)
                threading.Thread(
                    target=job.action_fn, args=job.args, daemon=True
                ).start()
                try:
                    job.next_fire = _next_fire(job.cron_expr).timestamp()
                except Exception as exc:
                    logger.error("[Scheduler] Next fire calc failed: %s", exc)
                    job.enabled = False


__all__ = ["Scheduler", "OneShot", "CronJob"]
