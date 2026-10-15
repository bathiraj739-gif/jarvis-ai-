"""
JARVIS Memory System — SQLite-backed persistent brain
=====================================================
Layers:
  1. Short-term buffer   – last N conversation turns (in-memory)
  2. Long-term store     – SQLite: facts, preferences, summaries
  3. Command history     – every intent + result logged
  4. Routines DB         – named recurring schedules
  5. Contacts           – name → phone/email/social

All storage lives in  <project>/memory/jarvis.db

Author: JARVIS Core
"""

from __future__ import annotations

import json
import logging
import sqlite3
import threading
import time
from collections import deque
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

logger = logging.getLogger("JARVIS.Memory")

DB_PATH = Path(__file__).resolve().parent / "memory_pkg" / "jarvis.db"


# ─── DB bootstrap ─────────────────────────────────────────────────────────────

_SCHEMA = """
CREATE TABLE IF NOT EXISTS long_term (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    category  TEXT    NOT NULL,          -- 'fact', 'preference', 'summary'
    key       TEXT    NOT NULL,
    value     TEXT    NOT NULL,
    created   REAL    NOT NULL,
    updated   REAL    NOT NULL
);
CREATE UNIQUE INDEX IF NOT EXISTS idx_lt_key ON long_term(category, key);

CREATE TABLE IF NOT EXISTS command_history (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    ts        REAL    NOT NULL,
    intent    TEXT    NOT NULL,
    raw_text  TEXT,
    result    TEXT,
    success   INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS contacts (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    name      TEXT    NOT NULL UNIQUE,
    phone     TEXT,
    email     TEXT,
    whatsapp  TEXT,
    telegram  TEXT,
    instagram TEXT,
    extra     TEXT    -- JSON blob
);

CREATE TABLE IF NOT EXISTS routines (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    name      TEXT    NOT NULL UNIQUE,
    cron_expr TEXT    NOT NULL,          -- e.g. '0 4 * * *'
    action    TEXT    NOT NULL,          -- JSON-encoded IntentResult dict
    enabled   INTEGER NOT NULL DEFAULT 1,
    created   REAL    NOT NULL
);

CREATE TABLE IF NOT EXISTS notes (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    title     TEXT,
    body      TEXT    NOT NULL,
    tags      TEXT,   -- comma-separated
    created   REAL    NOT NULL,
    updated   REAL    NOT NULL
);
"""


def _connect() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.executescript(_SCHEMA)
    conn.commit()
    return conn


# ─── Data classes ─────────────────────────────────────────────────────────────

@dataclass
class Contact:
    name:      str
    phone:     Optional[str] = None
    email:     Optional[str] = None
    whatsapp:  Optional[str] = None
    telegram:  Optional[str] = None
    instagram: Optional[str] = None
    extra:     Dict[str, Any] = field(default_factory=dict)


@dataclass
class Note:
    body:    str
    title:   Optional[str] = None
    tags:    List[str] = field(default_factory=list)
    id:      Optional[int] = None
    created: Optional[float] = None


@dataclass
class Routine:
    name:      str
    cron_expr: str
    action:    Dict[str, Any]
    enabled:   bool = True
    id:        Optional[int] = None


# ─── Short-term conversation buffer ──────────────────────────────────────────

class ShortTermMemory:
    """Circular buffer of the last `maxlen` conversation turns."""

    def __init__(self, maxlen: int = 20) -> None:
        self._buf: deque[Dict[str, str]] = deque(maxlen=maxlen)
        self._lock = threading.Lock()

    def add(self, role: str, content: str) -> None:
        with self._lock:
            self._buf.append({"role": role, "content": content})

    def get_history(self) -> List[Dict[str, str]]:
        with self._lock:
            return list(self._buf)

    def last_n(self, n: int = 6) -> List[Dict[str, str]]:
        with self._lock:
            return list(self._buf)[-n:]

    def clear(self) -> None:
        with self._lock:
            self._buf.clear()


# ─── Long-term memory ─────────────────────────────────────────────────────────

class LongTermMemory:
    """SQLite-backed persistent key-value store + structured tables."""

    def __init__(self) -> None:
        self._conn  = _connect()
        self._lock  = threading.Lock()
        logger.info("[Memory] SQLite DB at %s", DB_PATH)

    # ── Facts / Preferences ──────────────────────────────────────────────────

    def set(self, category: str, key: str, value: Any) -> None:
        """Upsert a fact or preference."""
        now = time.time()
        val = json.dumps(value) if not isinstance(value, str) else value
        with self._lock:
            self._conn.execute(
                """INSERT INTO long_term(category, key, value, created, updated)
                   VALUES(?,?,?,?,?)
                   ON CONFLICT(category, key)
                   DO UPDATE SET value=excluded.value, updated=excluded.updated""",
                (category, key, val, now, now),
            )
            self._conn.commit()

    def get(self, category: str, key: str, default: Any = None) -> Any:
        with self._lock:
            row = self._conn.execute(
                "SELECT value FROM long_term WHERE category=? AND key=?",
                (category, key),
            ).fetchone()
        if row is None:
            return default
        try:
            return json.loads(row["value"])
        except (json.JSONDecodeError, TypeError):
            return row["value"]

    def get_all(self, category: str) -> Dict[str, Any]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT key, value FROM long_term WHERE category=?", (category,)
            ).fetchall()
        result = {}
        for r in rows:
            try:
                result[r["key"]] = json.loads(r["value"])
            except Exception:
                result[r["key"]] = r["value"]
        return result

    # ── Command history ──────────────────────────────────────────────────────

    def log_command(
        self, intent: str, raw_text: str = "", result: str = "", success: bool = True
    ) -> None:
        with self._lock:
            self._conn.execute(
                "INSERT INTO command_history(ts, intent, raw_text, result, success) "
                "VALUES(?,?,?,?,?)",
                (time.time(), intent, raw_text, result, int(success)),
            )
            self._conn.commit()

    def recent_commands(self, n: int = 20) -> List[Dict]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM command_history ORDER BY ts DESC LIMIT ?", (n,)
            ).fetchall()
        return [dict(r) for r in rows]

    # ── Contacts ─────────────────────────────────────────────────────────────

    def upsert_contact(self, contact: Contact) -> None:
        extra = json.dumps(contact.extra)
        with self._lock:
            self._conn.execute(
                """INSERT INTO contacts(name, phone, email, whatsapp, telegram, instagram, extra)
                   VALUES(?,?,?,?,?,?,?)
                   ON CONFLICT(name)
                   DO UPDATE SET phone=excluded.phone, email=excluded.email,
                       whatsapp=excluded.whatsapp, telegram=excluded.telegram,
                       instagram=excluded.instagram, extra=excluded.extra""",
                (contact.name, contact.phone, contact.email,
                 contact.whatsapp or contact.phone,
                 contact.telegram, contact.instagram, extra),
            )
            self._conn.commit()

    def find_contact(self, name: str) -> Optional[Contact]:
        """Fuzzy name search (case-insensitive substring)."""
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM contacts WHERE lower(name) LIKE ?",
                (f"%{name.lower()}%",),
            ).fetchone()
        if row is None:
            return None
        return Contact(
            name=row["name"],
            phone=row["phone"],
            email=row["email"],
            whatsapp=row["whatsapp"],
            telegram=row["telegram"],
            instagram=row["instagram"],
            extra=json.loads(row["extra"] or "{}"),
        )

    def list_contacts(self) -> List[Contact]:
        with self._lock:
            rows = self._conn.execute("SELECT * FROM contacts ORDER BY name").fetchall()
        return [
            Contact(
                name=r["name"], phone=r["phone"], email=r["email"],
                whatsapp=r["whatsapp"], telegram=r["telegram"],
                instagram=r["instagram"], extra=json.loads(r["extra"] or "{}"),
            )
            for r in rows
        ]

    # ── Notes ────────────────────────────────────────────────────────────────

    def add_note(self, note: Note) -> int:
        now = time.time()
        tags_str = ",".join(note.tags)
        with self._lock:
            cur = self._conn.execute(
                "INSERT INTO notes(title, body, tags, created, updated) VALUES(?,?,?,?,?)",
                (note.title, note.body, tags_str, now, now),
            )
            self._conn.commit()
            return cur.lastrowid

    def search_notes(self, query: str = "", limit: int = 10) -> List[Note]:
        q = f"%{query.lower()}%"
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM notes WHERE lower(body) LIKE ? OR lower(title) LIKE ? "
                "ORDER BY updated DESC LIMIT ?",
                (q, q, limit),
            ).fetchall()
        return [
            Note(
                id=r["id"], body=r["body"], title=r["title"],
                tags=r["tags"].split(",") if r["tags"] else [],
                created=r["created"],
            )
            for r in rows
        ]

    def latest_note(self) -> Optional[Note]:
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM notes ORDER BY updated DESC LIMIT 1"
            ).fetchone()
        if row is None:
            return None
        return Note(id=row["id"], body=row["body"], title=row["title"],
                    created=row["created"])

    # ── Routines ─────────────────────────────────────────────────────────────

    def upsert_routine(self, routine: Routine) -> None:
        action_str = json.dumps(routine.action)
        with self._lock:
            self._conn.execute(
                """INSERT INTO routines(name, cron_expr, action, enabled, created)
                   VALUES(?,?,?,?,?)
                   ON CONFLICT(name)
                   DO UPDATE SET cron_expr=excluded.cron_expr,
                       action=excluded.action, enabled=excluded.enabled""",
                (routine.name, routine.cron_expr, action_str,
                 int(routine.enabled), time.time()),
            )
            self._conn.commit()

    def get_routines(self, enabled_only: bool = True) -> List[Routine]:
        clause = "WHERE enabled=1" if enabled_only else ""
        with self._lock:
            rows = self._conn.execute(
                f"SELECT * FROM routines {clause} ORDER BY name"
            ).fetchall()
        return [
            Routine(
                id=r["id"], name=r["name"], cron_expr=r["cron_expr"],
                action=json.loads(r["action"]), enabled=bool(r["enabled"]),
            )
            for r in rows
        ]

    def close(self) -> None:
        with self._lock:
            self._conn.close()


# ─── Unified memory facade ────────────────────────────────────────────────────

class Memory:
    """
    Single entry-point that wraps both short-term and long-term memory.
    Import this everywhere instead of the raw classes.
    """

    def __init__(self) -> None:
        self.short = ShortTermMemory(maxlen=30)
        self.long  = LongTermMemory()

        # Seed default preferences if DB is fresh
        if not self.long.get("preference", "owner"):
            self.long.set("preference", "owner", "Dhayalan")
            self.long.set("preference", "wake_time", "04:00")
            self.long.set("preference", "language", "en")
            self.long.set("preference", "personality_mode", "companion")
            logger.info("[Memory] Seeded default preferences.")

    # ── Convenience wrappers ─────────────────────────────────────────────────

    def remember(self, key: str, value: Any) -> None:
        self.long.set("fact", key, value)

    def recall(self, key: str, default: Any = None) -> Any:
        return self.long.get("fact", key, default)

    def preference(self, key: str, default: Any = None) -> Any:
        return self.long.get("preference", key, default)

    def set_preference(self, key: str, value: Any) -> None:
        self.long.set("preference", key, value)

    def add_turn(self, role: str, content: str) -> None:
        """Add a conversation turn to short-term memory."""
        self.short.add(role, content)

    def conversation_context(self, n: int = 8) -> List[Dict[str, str]]:
        """Last n turns for LLM context."""
        return self.short.last_n(n)

    def log(self, intent: str, raw: str, result: str, success: bool = True) -> None:
        self.long.log_command(intent, raw, result, success)


# Singleton
_memory_instance: Optional[Memory] = None


def get_memory() -> Memory:
    global _memory_instance
    if _memory_instance is None:
        _memory_instance = Memory()
    return _memory_instance


__all__ = ["Memory", "Contact", "Note", "Routine", "get_memory", "ShortTermMemory"]
