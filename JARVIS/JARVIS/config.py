"""
Global configuration settings for JARVIS.

This module centralizes environment loading, paths, and core
runtime options (debug flags, API keys, etc.).
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv


# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------

BASE_DIR: Path = Path(__file__).resolve().parent
PROJECT_ROOT: Path = BASE_DIR
MEMORY_DIR: Path = PROJECT_ROOT / "memory"
AUTOMATION_DIR: Path = PROJECT_ROOT / "automation"
LOG_DIR: Path = PROJECT_ROOT / "logs"
SECURITY_DIR: Path = PROJECT_ROOT / "security"


# ---------------------------------------------------------------------------
# Environment loading
# ---------------------------------------------------------------------------

def _load_env() -> None:
    """
    Load variables from a .env file in the project root if present,
    and from the repository root if present.
    """
    env_path = PROJECT_ROOT / ".env"
    if env_path.exists():
        load_dotenv(dotenv_path=env_path, override=False)
    repo_env_path = PROJECT_ROOT.parent.parent / ".env"
    if repo_env_path.exists():
        load_dotenv(dotenv_path=repo_env_path, override=False)


_load_env()


def env_str(key: str, default: Optional[str] = None) -> Optional[str]:
    """Fetch a string environment variable with an optional default."""
    return os.getenv(key, default)


def env_bool(key: str, default: bool = False) -> bool:
    """Fetch a boolean environment variable."""
    raw = os.getenv(key)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def env_int(key: str, default: int) -> int:
    """Fetch an integer environment variable."""
    raw = os.getenv(key)
    if raw is None:
        return default
    try:
        return int(raw)
    except ValueError:
        return default


# ---------------------------------------------------------------------------
# Core configuration values
# ---------------------------------------------------------------------------

DEBUG: bool = env_bool("JARVIS_DEBUG", False)

GROQ_API_KEY: Optional[str] = env_str("GROQ_API_KEY")
GROQ_MODEL: str = env_str("GROQ_MODEL", "llama-3.3-70b-versatile") or "llama-3.3-70b-versatile"
GROQ_INTENT_MODEL: str = env_str("GROQ_INTENT_MODEL", GROQ_MODEL) or GROQ_MODEL

DEEPSEEK_API_KEY: Optional[str] = env_str("DEEPSEEK_API_KEY")
DEEPSEEK_MODEL: str = env_str("DEEPSEEK_MODEL", "deepseek-chat") or "deepseek-chat"

ELEVENLABS_API_KEY: Optional[str] = env_str("ELEVENLABS_API_KEY")
SERPAPI_API_KEY: Optional[str] = env_str("SERPAPI_API_KEY")
OPENWEATHER_API_KEY: Optional[str] = env_str("OPENWEATHER_API_KEY")
NEWSAPI_API_KEY: Optional[str] = env_str("NEWSAPI_API_KEY")

DEFAULT_LANGUAGE: str = env_str("JARVIS_DEFAULT_LANGUAGE", "en") or "en"
DEFAULT_VOICE_ID: Optional[str] = env_str("JARVIS_DEFAULT_VOICE_ID")

SESSION_SECRET: str = env_str("JARVIS_SESSION_SECRET", "change_this_secret") or "change_this_secret"


# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------

JARVIS_LOG_FILE: Path = LOG_DIR / "jarvis.log"
ERROR_LOG_FILE: Path = LOG_DIR / "error.log"

# Ensure key directories exist at import time so other modules can rely on them.
for _directory in (MEMORY_DIR, AUTOMATION_DIR, LOG_DIR, SECURITY_DIR):
    _directory.mkdir(parents=True, exist_ok=True)


