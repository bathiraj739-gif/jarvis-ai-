"""Central JSON-based memory controller for JARVIS.

Step 6: implement all five memory types as JSON-backed stores:

* short_term   – rolling conversation buffer (last N turns)
* long_term    – durable facts/preferences about the user/world
* task_memory  – records of tasks, outcomes, and related notes
* emotion_log  – time-stamped mood/emotion samples
* habit_memory – observations of repeated behaviours over time

Each memory type has a small, explicit schema and is persisted as a single
JSON file under ``MEMORY_DIR``. The :class:`MemoryManager` is the high-level
entrypoint used by the brain system.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime
import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

from config import MEMORY_DIR


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


ISO8601 = "%Y-%m-%dT%H:%M:%S.%fZ"


def _utc_now_iso() -> str:
    return datetime.utcnow().strftime(ISO8601)


def _parse_iso(ts: str) -> datetime:
    return datetime.strptime(ts, ISO8601)


def _load_json(path: Path) -> Any:
    if not path.exists():
        return None
    try:
        with path.open("r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        # Corrupt or unreadable file – treat as empty but do not delete.
        return None


def _save_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


# ---------------------------------------------------------------------------
# Schemas
# ---------------------------------------------------------------------------


@dataclass
class ShortTermEntry:
    timestamp: str
    role: str
    content: str
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class LongTermEntry:
    id: str
    created_at: str
    updated_at: str
    summary: str
    importance: int = 1  # 1–5
    tags: List[str] = field(default_factory=list)
    data: Dict[str, Any] = field(default_factory=dict)


@dataclass
class TaskMemoryEntry:
    id: str
    created_at: str
    updated_at: str
    title: str
    status: str  # e.g. pending, in_progress, completed, failed
    outcome: Optional[str] = None
    notes: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class EmotionLogEntry:
    timestamp: str
    source: str  # e.g. "voice_mood_detector", "chat_sentiment"
    mood: str
    intensity: float
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class HabitMemoryEntry:
    id: str
    created_at: str
    updated_at: str
    description: str
    evidence_count: int = 1
    last_observed_at: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


# ---------------------------------------------------------------------------
# Per-type stores
# ---------------------------------------------------------------------------


class _BaseStore:
    """Small base class for JSON-backed list stores."""

    def __init__(self, path: Path) -> None:
        self._path = path

    @property
    def path(self) -> Path:
        return self._path


class ShortTermStore(_BaseStore):
    def __init__(self, path: Path, max_entries: int = 200) -> None:
        super().__init__(path)
        self.max_entries = max_entries

    def load(self) -> List[ShortTermEntry]:
        raw = _load_json(self.path) or []
        items: List[ShortTermEntry] = []
        for obj in raw:
            try:
                items.append(
                    ShortTermEntry(
                        timestamp=str(obj["timestamp"]),
                        role=str(obj.get("role", "")),
                        content=str(obj.get("content", "")),
                        metadata=dict(obj.get("metadata", {})),
                    )
                )
            except Exception:
                continue
        return items[-self.max_entries :]

    def save(self, entries: Sequence[ShortTermEntry]) -> None:
        data = [asdict(e) for e in entries[-self.max_entries :]]
        _save_json(self.path, data)

    def append(self, role: str, content: str, metadata: Optional[Dict[str, Any]] = None) -> None:
        entries = self.load()
        entries.append(
            ShortTermEntry(
                timestamp=_utc_now_iso(),
                role=role,
                content=content,
                metadata=metadata or {},
            )
        )
        self.save(entries)


class LongTermStore(_BaseStore):
    def load(self) -> List[LongTermEntry]:
        raw = _load_json(self.path) or []
        items: List[LongTermEntry] = []
        for obj in raw:
            try:
                items.append(
                    LongTermEntry(
                        id=str(obj["id"]),
                        created_at=str(obj["created_at"]),
                        updated_at=str(obj.get("updated_at", obj["created_at"])),
                        summary=str(obj.get("summary", "")),
                        importance=int(obj.get("importance", 1)),
                        tags=list(obj.get("tags", [])),
                        data=dict(obj.get("data", {})),
                    )
                )
            except Exception:
                continue
        return items

    def save(self, entries: Sequence[LongTermEntry]) -> None:
        data = [asdict(e) for e in entries]
        _save_json(self.path, data)

    def upsert(self, entry: LongTermEntry) -> None:
        entries = self.load()
        by_id = {e.id: e for e in entries}
        by_id[entry.id] = entry
        self.save(list(by_id.values()))


class TaskMemoryStore(_BaseStore):
    def load(self) -> List[TaskMemoryEntry]:
        raw = _load_json(self.path) or []
        items: List[TaskMemoryEntry] = []
        for obj in raw:
            try:
                items.append(
                    TaskMemoryEntry(
                        id=str(obj["id"]),
                        created_at=str(obj["created_at"]),
                        updated_at=str(obj.get("updated_at", obj["created_at"])),
                        title=str(obj.get("title", "")),
                        status=str(obj.get("status", "pending")),
                        outcome=obj.get("outcome"),
                        notes=list(obj.get("notes", [])),
                        metadata=dict(obj.get("metadata", {})),
                    )
                )
            except Exception:
                continue
        return items

    def save(self, entries: Sequence[TaskMemoryEntry]) -> None:
        data = [asdict(e) for e in entries]
        _save_json(self.path, data)

    def upsert(self, entry: TaskMemoryEntry) -> None:
        entries = self.load()
        by_id = {e.id: e for e in entries}
        by_id[entry.id] = entry
        self.save(list(by_id.values()))


class EmotionLogStore(_BaseStore):
    def load(self) -> List[EmotionLogEntry]:
        raw = _load_json(self.path) or []
        items: List[EmotionLogEntry] = []
        for obj in raw:
            try:
                items.append(
                    EmotionLogEntry(
                        timestamp=str(obj["timestamp"]),
                        source=str(obj.get("source", "")),
                        mood=str(obj.get("mood", "")),
                        intensity=float(obj.get("intensity", 0.0)),
                        metadata=dict(obj.get("metadata", {})),
                    )
                )
            except Exception:
                continue
        # Keep log naturally ordered by timestamp.
        items.sort(key=lambda e: _parse_iso(e.timestamp))
        return items

    def save(self, entries: Sequence[EmotionLogEntry]) -> None:
        data = [asdict(e) for e in entries]
        _save_json(self.path, data)

    def append(
        self,
        source: str,
        mood: str,
        intensity: float,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> None:
        entries = self.load()
        entries.append(
            EmotionLogEntry(
                timestamp=_utc_now_iso(),
                source=source,
                mood=mood,
                intensity=float(intensity),
                metadata=metadata or {},
            )
        )
        self.save(entries)


class HabitMemoryStore(_BaseStore):
    def load(self) -> List[HabitMemoryEntry]:
        raw = _load_json(self.path) or []
        items: List[HabitMemoryEntry] = []
        for obj in raw:
            try:
                items.append(
                    HabitMemoryEntry(
                        id=str(obj["id"]),
                        created_at=str(obj["created_at"]),
                        updated_at=str(obj.get("updated_at", obj["created_at"])),
                        description=str(obj.get("description", "")),
                        evidence_count=int(obj.get("evidence_count", 1)),
                        last_observed_at=obj.get("last_observed_at"),
                        metadata=dict(obj.get("metadata", {})),
                    )
                )
            except Exception:
                continue
        return items

    def save(self, entries: Sequence[HabitMemoryEntry]) -> None:
        data = [asdict(e) for e in entries]
        _save_json(self.path, data)

    def observe(self, habit_id: str, description: str, metadata: Optional[Dict[str, Any]] = None) -> None:
        entries = self.load()
        by_id = {e.id: e for e in entries}
        now = _utc_now_iso()

        if habit_id in by_id:
            h = by_id[habit_id]
            h.evidence_count += 1
            h.last_observed_at = now
            h.updated_at = now
            if metadata:
                h.metadata.update(metadata)
        else:
            by_id[habit_id] = HabitMemoryEntry(
                id=habit_id,
                created_at=now,
                updated_at=now,
                description=description,
                evidence_count=1,
                last_observed_at=now,
                metadata=metadata or {},
            )

        self.save(list(by_id.values()))


# ---------------------------------------------------------------------------
# MemoryManager – public API
# ---------------------------------------------------------------------------


class MemoryManager:
    """Facade over all JSON-backed memory types."""

    def __init__(self, base_dir: Optional[Path] = None) -> None:
        root = base_dir or MEMORY_DIR
        self.short_term = ShortTermStore(root / "short_term.json")
        self.long_term = LongTermStore(root / "long_term.json")
        self.task_memory = TaskMemoryStore(root / "task_memory.json")
        self.emotion_log = EmotionLogStore(root / "emotion_log.json")
        self.habit_memory = HabitMemoryStore(root / "habit_memory.json")

    def initialize(self):
        """Initialize memory system (for compatibility with main.py)."""
        # Ensure memory directory exists
        root = self.short_term.path.parent
        root.mkdir(parents=True, exist_ok=True)
        return True

    def store_memory(self, content: str, category: str = "general", tags: List[str] = None, metadata: Dict[str, Any] = None) -> str:
        """Store a memory entry (unified interface for brain integration)."""
        import uuid
        memory_id = str(uuid.uuid4())
        
        # Store in short-term for immediate access
        self.add_short_term(
            role="memory",
            content=content,
            metadata={
                "category": category,
                "tags": tags or [],
                "memory_id": memory_id,
                **(metadata or {})
            }
        )
        
        # Store in long-term for persistence
        self.upsert_long_term(
            entry_id=memory_id,
            summary=content,
            importance=1,
            tags=tags or [],
            data={"category": category, **(metadata or {})}
        )
        
        return memory_id

    def search_memories(self, query: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Search memories across all stores."""
        results = []
        
        # Search long-term memories
        long_term_entries = self.get_long_term()
        for entry in long_term_entries:
            if query.lower() in entry.summary.lower():
                results.append({
                    "id": entry.id,
                    "content": entry.summary,
                    "tags": entry.tags,
                    "timestamp": entry.created_at,
                    "source": "long_term"
                })
                if len(results) >= limit:
                    break
        
        return results[:limit]

    def get_recent_memories(self, category: str = None, limit: int = 5) -> List[Dict[str, Any]]:
        """Get recent memories from short-term store."""
        entries = self.get_short_term(limit=limit)
        results = []
        
        for entry in entries:
            if category and entry.metadata.get("category") != category:
                continue
                
            results.append({
                "content": entry.content,
                "category": entry.metadata.get("category", "general"),
                "tags": entry.metadata.get("tags", []),
                "timestamp": entry.timestamp,
                "source": "short_term"
            })
        
        return results

    # Short-term ------------------------------------------------------------

    def add_short_term(self, role: str, content: str, metadata: Optional[Dict[str, Any]] = None) -> None:
        self.short_term.append(role=role, content=content, metadata=metadata)

    def get_short_term(self, limit: int = 50) -> List[ShortTermEntry]:
        entries = self.short_term.load()
        return entries[-limit:]

    # Long-term -------------------------------------------------------------

    def upsert_long_term(
        self,
        entry_id: str,
        summary: str,
        importance: int = 1,
        tags: Optional[Sequence[str]] = None,
        data: Optional[Dict[str, Any]] = None,
    ) -> None:
        existing = {e.id: e for e in self.long_term.load()}
        now = _utc_now_iso()
        if entry_id in existing:
            e = existing[entry_id]
            e.summary = summary or e.summary
            e.importance = importance or e.importance
            if tags:
                e.tags = list(tags)
            if data:
                e.data.update(data)
            e.updated_at = now
            entry = e
        else:
            entry = LongTermEntry(
                id=entry_id,
                created_at=now,
                updated_at=now,
                summary=summary,
                importance=importance,
                tags=list(tags or []),
                data=data or {},
            )
        self.long_term.upsert(entry)

    def get_long_term(self) -> List[LongTermEntry]:
        return self.long_term.load()

    # Task memory -----------------------------------------------------------

    def upsert_task(
        self,
        task_id: str,
        title: str,
        status: str,
        outcome: Optional[str] = None,
        notes: Optional[Sequence[str]] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> None:
        existing = {t.id: t for t in self.task_memory.load()}
        now = _utc_now_iso()
        if task_id in existing:
            t = existing[task_id]
            t.title = title or t.title
            t.status = status or t.status
            if outcome is not None:
                t.outcome = outcome
            if notes:
                t.notes.extend(list(notes))
            if metadata:
                t.metadata.update(metadata)
            t.updated_at = now
            entry = t
        else:
            entry = TaskMemoryEntry(
                id=task_id,
                created_at=now,
                updated_at=now,
                title=title,
                status=status,
                outcome=outcome,
                notes=list(notes or []),
                metadata=metadata or {},
            )
        self.task_memory.upsert(entry)

    def get_tasks(self) -> List[TaskMemoryEntry]:
        return self.task_memory.load()

    # Emotion log -----------------------------------------------------------

    def log_emotion(
        self,
        source: str,
        mood: str,
        intensity: float,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> None:
        self.emotion_log.append(
            source=source,
            mood=mood,
            intensity=intensity,
            metadata=metadata,
        )

    def get_emotion_history(self, limit: int = 100) -> List[EmotionLogEntry]:
        entries = self.emotion_log.load()
        return entries[-limit:]

    # Habit memory ----------------------------------------------------------

    def observe_habit(
        self,
        habit_id: str,
        description: str,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> None:
        self.habit_memory.observe(habit_id=habit_id, description=description, metadata=metadata)

    def get_habits(self) -> List[HabitMemoryEntry]:
        return self.habit_memory.load()


__all__ = [
    "MemoryManager",
    "ShortTermEntry",
    "LongTermEntry",
    "TaskMemoryEntry",
    "EmotionLogEntry",
    "HabitMemoryEntry",
]
