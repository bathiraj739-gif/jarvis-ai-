"""
memory_pkg/__init__.py
========================
Exposes MemoryManager for use as:
    from memory_pkg.memory_manager import MemoryManager
    from memory_pkg import MemoryManager

Note: memory.py at root level is the primary SQLite-backed Memory class.
      This package (memory_pkg/) contains the JSON-based MemoryManager.
"""
# Direct re-export so callers can do `from memory_pkg import MemoryManager`
try:
    from memory_pkg.memory_manager import MemoryManager
    __all__ = ["MemoryManager"]
except Exception:
    # Graceful degrade — memory_pkg still importable
    __all__ = []
