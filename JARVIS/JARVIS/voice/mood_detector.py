"""Voice tone and sentiment analysis for mood detection.

For Step 3 we implement a lightweight, local heuristic mood detector that
operates only on acoustic features of the voice signal (no language model
required). Later steps can swap this out for a more advanced model.

The current implementation measures:
* RMS loudness
* Pitch (via autocorrelation)
* Spectral centroid

and classifies mood into a small set of coarse categories.
"""

from __future__ import annotations

import enum
import logging
from dataclasses import dataclass

import numpy as np

logger = logging.getLogger(__name__)


class Mood(str, enum.Enum):
    CALM = "calm"
    NEUTRAL = "neutral"
    HAPPY = "happy"
    EXCITED = "excited"
    ANGRY = "angry"


@dataclass
class MoodAnalysis:
    mood: Mood
    rms: float
    pitch_hz: float
    spectral_centroid_hz: float


class MoodDetector:
    """Simple acoustic-feature-based mood detector."""

    def __init__(self, sample_rate: int = 16_000) -> None:
        self.sample_rate = sample_rate

    def _rms(self, x: np.ndarray) -> float:
        return float(np.sqrt(np.mean(np.square(x.astype("float32")))))

    def _pitch(self, x: np.ndarray) -> float:
        """Estimate fundamental frequency using a basic autocorrelation method."""
        x = x.astype("float32")
        x = x - np.mean(x)
        if np.allclose(x, 0):
            return 0.0

        corr = np.correlate(x, x, mode="full")
        corr = corr[len(corr) // 2 :]

        # Limit search to plausible human pitch range (60–400 Hz).
        min_lag = int(self.sample_rate / 400)
        max_lag = int(self.sample_rate / 60)
        if max_lag >= len(corr):
            return 0.0

        segment = corr[min_lag:max_lag]
        peak_index = np.argmax(segment) + min_lag
        if corr[peak_index] <= 0:
            return 0.0
        return float(self.sample_rate / peak_index)

    def _spectral_centroid(self, x: np.ndarray) -> float:
        x = x.astype("float32")
        if np.allclose(x, 0):
            return 0.0
        spectrum = np.abs(np.fft.rfft(x))
        freqs = np.fft.rfftfreq(len(x), d=1.0 / self.sample_rate)
        if spectrum.sum() == 0:
            return 0.0
        return float(np.sum(freqs * spectrum) / np.sum(spectrum))

    def analyze(self, pcm16: np.ndarray) -> MoodAnalysis:
        """Analyze a PCM16 signal and return a coarse mood classification."""
        if pcm16.ndim != 1:
            pcm16 = pcm16.reshape(-1)

        x = pcm16.astype("float32") / 32768.0
        rms = self._rms(x)
        pitch = self._pitch(x)
        centroid = self._spectral_centroid(x)

        # Very simple rule-based classifier – good enough for a first version.
        if rms < 0.02:
            mood = Mood.CALM
        elif rms > 0.15 and centroid > 2500:
            mood = Mood.ANGRY
        elif rms > 0.12 and pitch > 220:
            mood = Mood.EXCITED
        elif pitch > 180:
            mood = Mood.HAPPY
        else:
            mood = Mood.NEUTRAL

        return MoodAnalysis(mood=mood, rms=rms, pitch_hz=pitch, spectral_centroid_hz=centroid)


__all__ = ["MoodDetector", "Mood", "MoodAnalysis"]
