"""Memory agent: reads and writes all memory types for JARVIS.

For Step 17 we integrate with the full MemoryManager system for persistent storage.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional

from .message_bus import Message, MessageBus


@dataclass
class MemorySnapshot:
    """In-memory snapshot of the current conversation."""

    messages: List[Message] = field(default_factory=list)


class MemoryAgent:
    """Manages both short-term conversational memory and long-term persistent memory."""

    def __init__(self, max_messages: int = 50) -> None:
        self.max_messages = max_messages
        self.memory_manager: Optional[object] = None

    def set_memory_manager(self, memory_manager) -> None:
        """Inject the persistent memory manager."""
        self.memory_manager = memory_manager

    def sync_from_bus(self, bus: MessageBus) -> MemorySnapshot:
        """Take a bounded snapshot of the bus history."""
        history = bus.history[-self.max_messages :]
        return MemorySnapshot(messages=history)

    def store_conversation(self, user_message: str, jarvis_reply: str, metadata: dict = None) -> None:
        """Store conversation in persistent memory."""
        if self.memory_manager:
            self.memory_manager.store_memory(
                content=user_message,
                category="conversation",
                tags=["user_input"],
                metadata=metadata or {}
            )
            
            self.memory_manager.store_memory(
                content=jarvis_reply,
                category="conversation", 
                tags=["jarvis_reply"],
                metadata=metadata or {}
            )

    def search_memories(self, query: str, limit: int = 10) -> List[dict]:
        """Search memories for relevant context."""
        if self.memory_manager:
            return self.memory_manager.search_memories(query, limit)
        return []

    def get_recent_memories(self, category: str = None, limit: int = 5) -> List[dict]:
        """Get recent memories for context."""
        if self.memory_manager:
            return self.memory_manager.get_recent_memories(category, limit)
        return []


__all__ = ["MemoryAgent", "MemorySnapshot"]
