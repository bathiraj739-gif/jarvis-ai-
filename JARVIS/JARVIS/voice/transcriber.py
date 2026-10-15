"""Groq Whisper-based speech-to-text for JARVIS.

This module exposes a small ``Transcriber`` class that accepts in‑memory WAV
bytes (or a file path) and uses Groq Whisper (``whisper-large-v3`` by default)
to produce text.
"""

from __future__ import annotations

import io
import logging
from dataclasses import dataclass
from typing import Optional, Union

from config import GROQ_API_KEY

logger = logging.getLogger(__name__)

try:
    from groq import Groq  # type: ignore
except Exception:  # noqa: BLE001
    Groq = None  # type: ignore[assignment,misc]


class TranscriptionError(RuntimeError):
    """Raised when speech-to-text fails."""


@dataclass
class TranscriberConfig:
    """Configuration for Groq Whisper STT."""

    model: str = "whisper-large-v3"
    language: Optional[str] = None


class Transcriber:
    """Groq Whisper-based speech-to-text helper."""

    def __init__(self, config: Optional[TranscriberConfig] = None) -> None:
        if Groq is None:
            raise TranscriptionError(
                "groq Python client is required. Install with `pip install groq`."
            )
        if not GROQ_API_KEY:
            raise TranscriptionError(
                "GROQ_API_KEY is not set. Add it to your .env before using STT."
            )

        self._config = config or TranscriberConfig()
        self._client = Groq(api_key=GROQ_API_KEY)

    def transcribe_wav_bytes(self, audio_bytes: bytes) -> str:
        """Transcribe a WAV/MP3/etc. audio payload kept in memory."""
        file_like = io.BytesIO(audio_bytes)
        file_like.name = "audio.wav"  # Groq expects a filename-like attribute

        try:
            result = self._client.audio.transcriptions.create(  # type: ignore[call-arg]
                file=file_like,
                model=self._config.model,
                language=self._config.language,
            )
        except Exception as exc:  # noqa: BLE001
            logger.exception("Groq transcription failed: %s", exc)
            raise TranscriptionError(f"Groq transcription failed: {exc}") from exc

        text = getattr(result, "text", None) or ""
        return text.strip()

    def transcribe_file(self, path: Union[str, "os.PathLike[str]"]) -> str:  # type: ignore[name-defined]
        """Transcribe an audio file directly from disk."""
        import os

        if not os.path.exists(path):
            raise TranscriptionError(f"Audio file does not exist: {path}")

        with open(path, "rb") as f:
            audio_bytes = f.read()
        return self.transcribe_wav_bytes(audio_bytes)


__all__ = ["Transcriber", "TranscriberConfig", "TranscriptionError"]
