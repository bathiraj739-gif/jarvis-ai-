"""
JARVIS Audio Engine v10
========================
Wake Word Detection:
  Phase 1: Amplitude threshold (fast, CPU-cheap)
  Phase 2: Groq Whisper STT check (only when Phase 1 triggers)
  Wake words: "jarvis", "hey jarvis", "ok jarvis"
  Confidence: >= 50%

Command Recorder:
  - Starts recording when speech amplitude is detected
  - Stops after CMD_SILENCE_S seconds of silence
  - Max CMD_MAX_S seconds total
"""

import io
import logging
import threading
import time
import wave
from dataclasses import dataclass
from typing import Callable, Optional

import numpy as np

logger = logging.getLogger("JARVIS.Audio")

# ─── Audio constants ──────────────────────────────────────────────────────────
SAMPLE_RATE    = 16_000
CHANNELS       = 1
WAKE_CHUNK_S   = 1.0      # length of each captured buffer for wake STT
STEP_S         = 0.1      # how often we read from mic (100ms steps)
CMD_MAX_S      = 12.0     # max command length
CMD_SILENCE_S  = 1.2      # stop recording after this silence
CMD_CHUNK_MS   = 30       # chunk size for command recording


@dataclass
class AudioConfig:
    sample_rate:    int   = SAMPLE_RATE
    channels:       int   = CHANNELS
    wake_chunk_s:   float = WAKE_CHUNK_S
    wake_overlap_s: float = 0.4
    cmd_max_s:      float = CMD_MAX_S
    cmd_silence_s:  float = CMD_SILENCE_S
    cmd_chunk_ms:   int   = CMD_CHUNK_MS
    device_index:   Optional[int] = None
    mic_gain:       float = 1.0


def to_wav_bytes(pcm: np.ndarray, sample_rate: int = SAMPLE_RATE) -> bytes:
    """Convert int16 numpy PCM array to WAV bytes."""
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm.astype(np.int16).tobytes())
    return buf.getvalue()


# ─── Backward compat stub ─────────────────────────────────────────────────────
class NoiseCalibrator:
    """Kept for backward compatibility. Not used by v10 pipeline."""
    def __init__(self, cfg: AudioConfig): pass
    def calibrate(self) -> float: return 500.0


# ─── WAKE WORD DETECTOR ───────────────────────────────────────────────────────

class WakeDetector:
    """
    Hybrid wake word detector.

    Phase 1: Amplitude gate — reads mic in 100ms steps.
             If max amplitude in step > threshold → capture a 1s buffer.

    Phase 2: STT check — send the buffer to Groq Whisper.
             If transcription contains a wake word AND confidence >= 50% → activate.

    check_fn: callable that accepts wav_bytes (bytes) and returns an STTResult
              (with .text: str and .confidence: float).
    threshold: float in range [0.0, 1.0] — fraction of int16 max (32768).
               Default 0.03 ≈ 980 in raw PCM. Good for normal speaking volume.
    """

    WAKE_WORDS = ["jarvis", "hey jarvis", "ok jarvis", "hey jarves", "ok jarves", "travis", "service", "jarves"]
    WAKE_CONF  = 0.50   # minimum STT confidence to confirm wake

    def __init__(
        self,
        threshold: float,
        check_fn: Callable,
        cfg: Optional[AudioConfig] = None,
    ) -> None:
        self._cfg       = cfg or AudioConfig()
        self._check_fn  = check_fn   # (bytes) -> STTResult
        self._found     = threading.Event()

        # Convert normalised [0,1] → raw int16 amplitude
        self._amp_threshold = int(threshold * 32768) if threshold <= 1.0 else int(threshold)
        logger.info("[Wake] Amplitude threshold: %d / 32768", self._amp_threshold)

    def listen(self) -> None:
        """Block until a wake word is detected."""
        import sounddevice as sd

        cfg     = self._cfg
        sr      = cfg.sample_rate
        step_sz = int(sr * STEP_S)                    # 100ms
        buf_sz  = int(sr * cfg.wake_chunk_s)           # 1.0s buffer for STT

        self._found.clear()
        buf = np.zeros(buf_sz, dtype="int16")
        _last_stt = 0.0   # rate-limit STT calls

        print(f"\n  [IDLE] Listening for 'Jarvis'...  (amp>{self._amp_threshold})", flush=True)

        with sd.InputStream(
            samplerate=sr,
            blocksize=step_sz,
            channels=cfg.channels,
            dtype="int16",
            device=cfg.device_index,
        ) as stream:
            while not self._found.is_set():
                data, _ = stream.read(step_sz)
                step_pcm = data.reshape(-1)

                # Apply mic gain
                if cfg.mic_gain != 1.0:
                    step_pcm = np.clip(
                        (step_pcm.astype(np.float32) * cfg.mic_gain),
                        -32768, 32767
                    ).astype(np.int16)

                # Update sliding buffer
                buf = np.concatenate([buf, step_pcm])[-buf_sz:]

                # Phase 1: amplitude gate
                max_amp = int(np.abs(step_pcm).max())
                
                # [DEBUG] Print amp every 1 second (10 steps)
                if int(time.time() * 10) % 10 == 0:
                    print(f"[AUDIO LEVEL]: {max_amp} (Threshold: {self._amp_threshold})", flush=True)

                if max_amp > self._amp_threshold:
                    now = time.time()
                    if now - _last_stt > 0.5:   # max 2 STT calls/sec
                        print(f"\n  [DEBUG] Gate Triggered ({max_amp})! Checking STT...")
                        _last_stt = now
                        wav = to_wav_bytes(buf.copy(), sr)
                        threading.Thread(
                            target=self._check,
                            args=(wav,),
                            daemon=True,
                        ).start()

    def _check(self, wav_bytes: bytes) -> None:
        """Phase 2: Send to STT, check for wake word."""
        try:
            result = self._check_fn(wav_bytes)   # STTResult
            txt    = result.text.lower().strip()
            conf   = result.confidence

            if txt:
                print(f"  [DEBUG TEXT]: {txt!r} (conf: {conf:.2f})")

            if not txt:
                return

            # Log every strong detection for debugging
            if conf >= 0.3:
                logger.debug("[Wake] STT: %r  conf=%.2f", txt, conf)

            # Wake word confirmed
            if conf >= self.WAKE_CONF and any(ww in txt for ww in self.WAKE_WORDS):
                logger.info("[Wake] ✓ Wake word detected: %r (conf %.0f%%)", txt, conf * 100)
                self._found.set()

        except Exception as exc:
            logger.error("[Wake] STT check error: %s", exc)


# ─── COMMAND RECORDER ─────────────────────────────────────────────────────────

class CommandRecorder:
    """
    Records a voice command after wake word is detected.

    Algorithm:
      - Read mic in CMD_CHUNK_MS chunks
      - Start recording when amplitude > threshold (speech began)
      - Stop after CMD_SILENCE_S seconds of silence below threshold
      - Hard stop at CMD_MAX_S seconds
      - Time-out (return None) if no speech in 4 seconds
    """

    def __init__(self, threshold: float = 0.02, cfg: Optional[AudioConfig] = None):
        self._cfg = cfg or AudioConfig()
        # Convert normalised threshold to int16 amplitude
        self._amp_thr = int(threshold * 32768) if threshold <= 1.0 else int(threshold)

    def record(self) -> Optional[bytes]:
        """Return WAV bytes of the command."""
        import sounddevice as sd
        import time

        cfg      = self._cfg
        sr       = cfg.sample_rate
        ch_sz    = int(sr * cfg.cmd_chunk_ms / 1000)   # 480 samples @ 30ms

        silence_limit  = int(cfg.cmd_silence_s * 1000 / cfg.cmd_chunk_ms)
        max_chunks     = int(cfg.cmd_max_s     * 1000 / cfg.cmd_chunk_ms)
        min_chunks     = max(8, int(0.8 * 1000 / cfg.cmd_chunk_ms))   # keep short commands responsive

        buf            = []
        speech_chunks  = 0

        with sd.InputStream(
            samplerate=sr,
            blocksize=ch_sz,
            channels=1,
            dtype="int16",
            device=cfg.device_index,
        ) as stream:
            
            # Step 1: Wait for speech endlessly
            while True:
                data, _ = stream.read(ch_sz)
                chunk = data.reshape(-1)
                amp = int(np.abs(chunk).max())
                
                # Print roughly a few times a second so it's readable
                if int(time.time() * 10) % 5 == 0:
                    print(f"[AUDIO LEVEL]: {amp}", flush=True)
                
                if amp > self._amp_thr:
                    print("[RECORDING START]", flush=True)
                    try:
                        import winsound
                        winsound.Beep(1500, 200)
                    except:
                        pass
                    buf.append(chunk.copy())
                    break
            
            # Step 2: Speech detected, record exactly min 3.0s, stop after silence or max
            silence_count = 0
            for _ in range(max_chunks - 1):
                data, _ = stream.read(ch_sz)
                chunk = data.reshape(-1)
                amp = int(np.abs(chunk).max())
                buf.append(chunk.copy())

                if amp > self._amp_thr:
                    silence_count = 0
                    speech_chunks += 1
                else:
                    silence_count += 1
                
                # Stop once we've heard enough speech and then enough silence.
                if silence_count >= silence_limit:
                    if len(buf) >= min_chunks and speech_chunks >= 4:
                        break

        print("[RECORDING STOP]", flush=True)
        try:
            import winsound
            winsound.Beep(800, 200)
        except:
            pass
        
        pcm = np.concatenate(buf)
        # Trim leading and trailing quiet chunks so Whisper gets cleaner speech.
        frame_samples = ch_sz
        threshold = self._amp_thr
        start = 0
        end = len(pcm)

        for i in range(0, len(pcm), frame_samples):
            if int(np.abs(pcm[i:i + frame_samples]).max()) > threshold:
                start = max(0, i - frame_samples)
                break

        for i in range(len(pcm), frame_samples, -frame_samples):
            if int(np.abs(pcm[max(0, i - frame_samples):i]).max()) > threshold:
                end = min(len(pcm), i + frame_samples)
                break

        pcm = pcm[start:end]
        if pcm.size == 0:
            return None
        return to_wav_bytes(pcm, sr)


__all__ = [
    "AudioConfig", "NoiseCalibrator",
    "WakeDetector", "CommandRecorder",
    "to_wav_bytes",
]
