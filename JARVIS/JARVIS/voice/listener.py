"""Microphone listener and audio capture for JARVIS.

This module provides a small, focused abstraction for capturing raw PCM16
audio from the system microphone. It is intentionally “dumb” – higher‑level
modules (VAD, STT, mood detection) decide how long to record and what to do
with the audio.
"""

from __future__ import annotations

import contextlib
import logging
from dataclasses import dataclass
from typing import Generator, Iterable, Optional

import numpy as np

from config import DEBUG

try:
    import sounddevice as sd  # type: ignore
except Exception:  # noqa: BLE001
    sd = None  # type: ignore[assignment]


logger = logging.getLogger(__name__)


class MicrophoneError(RuntimeError):
    """Raised when the microphone cannot be used."""


@dataclass
class MicrophoneConfig:
    """Configuration for microphone capture."""

    sample_rate: int = 16_000
    channels: int = 1
    frame_duration_ms: int = 30
    device_index: Optional[int] = None

    @property
    def frame_samples(self) -> int:
        return int(self.sample_rate * self.frame_duration_ms / 1000)


class MicrophoneListener:
    """Simple wrapper around sounddevice for pulling audio frames."""

    def __init__(self, config: Optional[MicrophoneConfig] = None) -> None:
        if sd is None:
            raise MicrophoneError(
                "sounddevice is required but not available. Install with `pip install sounddevice`."
            )
        self._config = config or MicrophoneConfig()
        if DEBUG:
            logger.debug("Initialized MicrophoneListener with config=%s", self._config)

    @contextlib.contextmanager
    def _input_stream(self):
        """Context manager yielding a configured InputStream."""
        stream = sd.InputStream(
            samplerate=self._config.sample_rate,
            channels=self._config.channels,
            blocksize=self._config.frame_samples,
            dtype="int16",
            device=self._config.device_index,
        )
        try:
            stream.start()
            yield stream
        finally:
            stream.stop()
            stream.close()

    def frames(self) -> Generator[np.ndarray, None, None]:
        """Yield successive PCM16 frames from the microphone indefinitely."""
        with self._input_stream() as stream:
            while True:
                data, _overflowed = stream.read(self._config.frame_samples)
                # sounddevice returns a 2D array (frames, channels); flatten to mono
                mono = data.reshape(-1).astype("int16")
                yield mono

    def record_seconds(self, seconds: float) -> np.ndarray:
        """Record a fixed number of seconds and return a single PCM16 array."""
        total_samples = int(self._config.sample_rate * seconds)
        buffer = []
        collected = 0

        for frame in self.frames():
            remaining = total_samples - collected
            if remaining <= 0:
                break
            if len(frame) > remaining:
                frame = frame[:remaining]
            buffer.append(frame)
            collected += len(frame)

        if not buffer:
            return np.zeros(0, dtype="int16")
        return np.concatenate(buffer, axis=0)

    @staticmethod
    def to_wav_bytes(
        samples: Iterable[int] | np.ndarray,
        sample_rate: int,
    ) -> bytes:
        """Encode PCM16 samples into an in-memory WAV file."""
        import io
        import wave

        arr = np.asarray(samples, dtype=np.int16)
        buffer = io.BytesIO()
        with wave.open(buffer, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)  # 16-bit
            wf.setframerate(sample_rate)
            wf.writeframes(arr.tobytes())
        return buffer.getvalue()


__all__ = ["MicrophoneListener", "MicrophoneConfig", "MicrophoneError"]
