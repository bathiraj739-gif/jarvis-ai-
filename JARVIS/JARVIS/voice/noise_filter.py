"""Silero VAD-based noise filtering for captured audio.

This wraps the Silero VAD model to filter out non-speech frames from raw
PCM16 audio, producing a cleaner signal for transcription and mood analysis.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Generator, Iterable, List, Optional

import numpy as np

from config import DEBUG

logger = logging.getLogger(__name__)

try:
    import torch  # type: ignore
    TORCH_AVAILABLE = True
except Exception:  # noqa: BLE001
    torch = None  # type: ignore[assignment]
    TORCH_AVAILABLE = False


class NoiseFilterError(RuntimeError):
    """Raised when the VAD model cannot be initialized or used."""


@dataclass
class VADConfig:
    """Configuration for Silero VAD."""

    sample_rate: int = 16_000
    threshold: float = 0.5  # Probability threshold for speech
    device: str = "cpu"


class SileroVADFilter:
    """Silero VAD wrapper for frame-level speech detection."""

    def __init__(self, config: Optional[VADConfig] = None) -> None:
        if not TORCH_AVAILABLE:
            logger.warning("PyTorch not available. VAD filter will pass audio through unchanged.")
            self._model = None
            self._utils = None
            self._config = config or VADConfig()
            return

        self._config = config or VADConfig()
        try:
            self._model, self._utils = torch.hub.load(  # type: ignore[attr-defined]
                repo_or_dir="snakers4/silero-vad",
                model="silero_vad",
                trust_repo=True,
            )
            self._model.to(self._config.device)
            (  # type: ignore[misc]
                self._get_speech_timestamps,
                _save_audio,
                _read_audio,
                _VADIterator,
                _collect_chunks,
            ) = self._utils
            if DEBUG:
                logger.debug("Loaded Silero VAD model on device=%s", self._config.device)
        except Exception as e:
            logger.warning(f"Failed to load Silero VAD model: {e}. VAD will pass audio through unchanged.")
            self._model = None
            self._utils = None

    def speech_timestamps(self, pcm: np.ndarray) -> List[dict]:
        """Return a list of speech segments (start/end indices in samples)."""
        if self._model is None:
            # VAD not available, return entire audio as single speech segment
            return [{"start": 0, "end": len(pcm)}]
        
        if pcm.ndim != 1:
            pcm = pcm.reshape(-1)

        tensor = torch.from_numpy(pcm.astype("float32") / 32768.0)  # type: ignore[call-arg]
        timestamps = self._get_speech_timestamps(
            tensor,
            self._model,
            sampling_rate=self._config.sample_rate,
            threshold=self._config.threshold,
        )
        return timestamps

    def filter_speech(self, pcm: np.ndarray) -> np.ndarray:
        """Return a concatenated array of all detected speech segments."""
        if self._model is None:
            # VAD not available, return audio unchanged
            return pcm
        
        ts = self.speech_timestamps(pcm)
        if not ts:
            return np.zeros(0, dtype="int16")

        chunks: List[np.ndarray] = []
        for seg in ts:
            start = seg["start"]
            end = seg["end"]
            chunks.append(pcm[start:end])
        return np.concatenate(chunks, axis=0).astype("int16")

    def iter_speech_frames(
        self,
        frames: Iterable[np.ndarray],
    ) -> Generator[np.ndarray, None, None]:
        """Yield only those frames that contain speech, based on average VAD score."""
        if self._model is None:
            # VAD not available, yield all frames
            for frame in frames:
                if frame.ndim != 1:
                    frame = frame.reshape(-1)
                yield frame.astype("int16")
            return
            
        for frame in frames:
            if frame.ndim != 1:
                frame = frame.reshape(-1)
            tensor = torch.from_numpy(frame.astype("float32") / 32768.0)  # type: ignore[call-arg]
            with torch.no_grad():
                prob = self._model(tensor.to(self._config.device), self._config.sample_rate).item()
            if prob >= self._config.threshold:
                yield frame.astype("int16")


__all__ = ["SileroVADFilter", "VADConfig", "NoiseFilterError"]
