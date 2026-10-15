"""Porcupine wake word detection for ``Hey JARVIS``.

This module wraps Picovoice Porcupine and a microphone input stream to provide
simple, blocking wake word detection that other parts of the system can use.

The design keeps responsibilities narrow:
* ``WakeWordDetector`` owns the Porcupine engine lifecycle.
* ``WakeWordDetector.listen_for_wake`` opens a temporary microphone stream and
  blocks until the wake word is detected (or an optional timeout is reached).

This keeps it easy to integrate into the main loop later:

    detector = WakeWordDetector()
    detector.listen_for_wake()
    # → proceed with recording, STT, etc.
"""

from __future__ import annotations

import contextlib
import logging
import time
from dataclasses import dataclass
from typing import Optional

import numpy as np

from config import DEBUG, env_str

try:  # Heavy dependency, so import lazily/fail gracefully.
    import pvporcupine  # type: ignore
    import sounddevice as sd  # type: ignore
except Exception:  # noqa: BLE001
    pvporcupine = None  # type: ignore[assignment]
    sd = None  # type: ignore[assignment]


logger = logging.getLogger(__name__)


class WakeWordError(RuntimeError):
    """Raised when the wake word detector cannot be initialized or run."""


@dataclass
class WakeWordConfig:
    """Configuration for Porcupine wake word detection."""

    access_key: Optional[str]
    keyword: str = "hey jarvis"
    sensitivity: float = 0.6
    audio_device_index: Optional[int] = None


class WakeWordDetector:
    """Blocking wake word detector powered by Porcupine."""

    def __init__(self, config: Optional[WakeWordConfig] = None) -> None:
        if pvporcupine is None:
            raise WakeWordError(
                "pvporcupine and sounddevice are required but could not be imported. "
                "Install with `pip install pvporcupine sounddevice`."
            )

        access_key = env_str("PORCUPINE_ACCESS_KEY")
        cfg = config or WakeWordConfig(access_key=access_key)
        if not cfg.access_key:
            raise WakeWordError(
                "PORCUPINE_ACCESS_KEY is not set. Add it to your .env before using wake word detection."
            )

        self._config = cfg
        self._porcupine = pvporcupine.create(
            access_key=cfg.access_key,
            keywords=[cfg.keyword],
            sensitivities=[cfg.sensitivity],
        )
        self._sample_rate: int = self._porcupine.sample_rate
        self._frame_length: int = self._porcupine.frame_length

        if DEBUG:
            logger.debug(
                "Initialized Porcupine wake word detector: keyword=%s, sample_rate=%s, frame_length=%s",
                cfg.keyword,
                self._sample_rate,
                self._frame_length,
            )

    @property
    def sample_rate(self) -> int:
        return self._sample_rate

    @property
    def frame_length(self) -> int:
        return self._frame_length

    def close(self) -> None:
        """Release underlying Porcupine resources."""
        if self._porcupine is not None:
            self._porcupine.delete()
            self._porcupine = None

    def __del__(self) -> None:  # pragma: no cover - destructor best-effort only
        with contextlib.suppress(Exception):
            self.close()

    @contextlib.contextmanager
    def _input_stream(self):
        """Context manager yielding a sounddevice.InputStream configured for Porcupine."""
        if sd is None:
            raise WakeWordError(
                "sounddevice is not available. Install it with `pip install sounddevice`."
            )

        stream = sd.InputStream(
            samplerate=self._sample_rate,
            blocksize=self._frame_length,
            channels=1,
            dtype="int16",
            device=self._config.audio_device_index,
        )
        try:
            stream.start()
            yield stream
        finally:
            stream.stop()
            stream.close()

    def listen_for_wake(self, timeout: Optional[float] = None) -> bool:
        """Block until the wake word is detected or an optional timeout elapses.

        Returns:
            True if the wake word was detected, False if timed out.
        """
        start_time = time.monotonic()
        logger.info("Listening for wake word '%s'...", self._config.keyword)

        with self._input_stream() as stream:
            while True:
                if timeout is not None and (time.monotonic() - start_time) >= timeout:
                    logger.info("Wake word listening timed out after %.2f seconds.", timeout)
                    return False

                audio, _overflowed = stream.read(self._frame_length)
                pcm = np.frombuffer(audio, dtype=np.int16)
                result = self._porcupine.process(pcm)

                if result >= 0:
                    logger.info("Wake word detected (index=%s).", result)
                    return True


__all__ = ["WakeWordDetector", "WakeWordConfig", "WakeWordError"]
