import io
import logging
import os
import re
import time
from dataclasses import dataclass
from typing import Optional, Tuple

logger = logging.getLogger("JARVIS.STT")

# ─── Phrases Whisper produces on silence / noise (misfire list) ─────────────────
_NOISE_PHRASES = {
    "thank you", "thanks for watching", "you", ".", " ", "",
    "bye", "bye bye", "okay", "ok", "hmm", "um", "uh",
    "subtitles by", "amara.org", "♪", "music", "[music]",
    "www.", ".com", "subscribe", "please subscribe",
    "thank you.", "okay.", "ok.", "thanks", "thanks.",
}

_MIN_LEN = 2
_SINGLE_GARBAGE = {"the", "a", "an", "i", "oh", "ah", "uh", "um"}
_WEAK_PATTERNS = (
    re.compile(r"^(okay|ok|thank you|thanks)[\W_]*$", re.IGNORECASE),
    re.compile(r"^[a-z]{1,3}(?:\s+[a-z]{1,3}){0,2}$", re.IGNORECASE),
)


@dataclass
class STTConfig:
    model: str = "tiny.en"                # for faster-whisper local
    language: str = "en"
    confidence_threshold: float = 0.70
    max_retries: int = 2
    retry_delay_s: float = 0.8
    use_local: bool = True               # prioritized faster-whisper


@dataclass
class STTResult:
    text: str
    confidence: float
    low_confidence: bool
    latency_ms: int





class FasterWhisperSTT:
    """Local STT via faster-whisper (no internet required)."""

    def __init__(self, model_size: str = "tiny.en"):
        from faster_whisper import WhisperModel
        import torch
        device = "cuda" if torch.cuda.is_available() else "cpu"
        # use int8 for fast CPU inference
        compute_type = "float16" if device == "cuda" else "int8"
        self._model = WhisperModel(model_size, device=device, compute_type=compute_type)

    def transcribe(self, wav_bytes: bytes) -> str:
        file_like = io.BytesIO(wav_bytes)
        segments, info = self._model.transcribe(
            file_like,
            beam_size=3,
            vad_filter=True,
            hallucination_silence_threshold=1.2,
            language="en",
        )
        text = " ".join([s.text for s in segments]).strip()
        return text


class STTEngine:
    """Unified engine that uses local FasterWhisper STT completely offline."""

    def __init__(self, cfg: Optional[STTConfig] = None):
        self._cfg = cfg or STTConfig()
        self._local: Optional[FasterWhisperSTT] = None

        if self._cfg.use_local:
            try:
                self._local = FasterWhisperSTT(self._cfg.model)
                logger.info("[STT] Local engine (faster-whisper) initialized.")
            except Exception as e:
                logger.warning("[STT] Local engine failed to load: %s", e)

        if not self._local:
            raise RuntimeError("No STT engine (local) could be initialized.")

    def transcribe(self, wav_bytes: bytes) -> STTResult:
        t0 = time.perf_counter()
        text = ""
        engine_used = "none"

        # 1. Try local
        if self._local:
            try:
                text = self._local.transcribe(wav_bytes)
                text = self._normalize_text(text)
                engine_used = "local"
            except Exception as e:
                logger.warning("[STT] Local transcription failed: %s", e)

        latency_ms = int((time.perf_counter() - t0) * 1000)
        confidence = self._score(text)
        low_conf   = confidence < self._cfg.confidence_threshold

        logger.info(
            "[STT] engine=%s text=%r conf=%.2f latency=%dms",
            engine_used, text, confidence, latency_ms
        )
        return STTResult(
            text=text,
            confidence=confidence,
            low_confidence=low_conf,
            latency_ms=latency_ms,
        )

    def _score(self, text: str) -> float:
        """Heuristic confidence proxy."""
        if not text: return 0.0
        t = text.lower().strip()
        if t in _NOISE_PHRASES: return 0.05
        if len(t) < _MIN_LEN: return 0.1
        words = t.split()
        if len(words) == 1 and words[0] in _SINGLE_GARBAGE: return 0.15
        alpha_ratio = sum(c.isalpha() for c in t) / max(len(t), 1)
        if alpha_ratio < 0.4: return 0.2
        if any(p.match(t) for p in _WEAK_PATTERNS): return 0.2
        word_score = min(len(words) / 4, 1.0)
        return 0.6 + 0.4 * word_score

    def _normalize_text(self, text: str) -> str:
        t = re.sub(r"\s+", " ", text).strip()
        t = re.sub(r"^[,.;:!?]+|[,.;:!?]+$", "", t).strip()
        lowered = t.lower()
        if lowered in _NOISE_PHRASES:
            return ""
        if any(p.match(lowered) for p in _WEAK_PATTERNS):
            return ""
        return t


__all__ = ["STTEngine", "STTConfig", "STTResult"]


__all__ = ["STTEngine", "STTConfig", "STTResult"]
