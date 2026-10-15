"""Central message bus for inter-agent communication.

The first version of the bus is deliberately simple and synchronous:

* A :class:`Message` dataclass encapsulates content plus lightweight metadata.
* :class:`MessageBus` stores an append-only history for inspection and debugging.
* Agents receive both the message and the bus, and can emit follow-up messages
  in a controlled way.

Later iterations can swap this out for a more advanced event loop or an
actual actor system without changing agent interfaces too much.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional


@dataclass
class Message:
    """A single message flowing through the brain system."""

    role: str
    content: str
    sender: str
    target: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.utcnow)
    metadata: Dict[str, Any] = field(default_factory=dict)


class MessageBus:
    """In-memory, synchronous message bus."""

    def __init__(self) -> None:
        self._history: List[Message] = []

    def post(self, message: Message) -> None:
        """Append a message to the history."""
        self._history.append(message)

    @property
    def history(self) -> List[Message]:
        """Return the full, ordered history (immutable outside)."""
        return list(self._history)

    def last(self, role: Optional[str] = None) -> Optional[Message]:
        """Return the last message, optionally filtered by role."""
        if role is None:
            return self._history[-1] if self._history else None
        for msg in reversed(self._history):
            if msg.role == role:
                return msg
        return None


__all__ = ["Message", "MessageBus"]
