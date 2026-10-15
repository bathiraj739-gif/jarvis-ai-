"""Camera and audio recording control for JARVIS via Termux."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path
from typing import Optional


class CameraControlError(RuntimeError):
    """Raised when camera or recording commands fail."""


def _ensure_binary(name: str) -> str:
    path = shutil.which(name)
    if not path:
        raise CameraControlError(
            f"Required command '{name}' not found. Ensure Termux and termux-api are installed."
        )
    return path


def take_photo(output_path: Path) -> None:
    """Capture a photo to the given path using `termux-camera-photo`."""
    binary = _ensure_binary("termux-camera-photo")
    output_path = output_path.expanduser()
    try:
        subprocess.run(
            [binary, str(output_path)],
            check=True,
            capture_output=True,
            text=True,
        )
    except subprocess.CalledProcessError as exc:  # noqa: PERF203
        raise CameraControlError(f"Failed to capture photo: {exc.stderr}") from exc


def record_video(output_path: Path, duration_seconds: Optional[int] = None) -> None:
    """Record a video using `termux-camera-video` (if available)."""
    binary = shutil.which("termux-camera-video")
    if not binary:
        raise CameraControlError(
            "termux-camera-video not found. Install or update termux-api for video recording support."
        )

    cmd = [binary, str(output_path.expanduser())]
    if duration_seconds is not None and duration_seconds > 0:
        cmd.extend(["-l", str(duration_seconds)])

    try:
        subprocess.run(cmd, check=True, capture_output=True, text=True)
    except subprocess.CalledProcessError as exc:  # noqa: PERF203
        raise CameraControlError(f"Failed to record video: {exc.stderr}") from exc


def record_audio(output_path: Path, duration_seconds: Optional[int] = None) -> None:
    """Record audio via `termux-microphone-record`."""
    binary = _ensure_binary("termux-microphone-record")
    output_path = output_path.expanduser()

    # Start recording.
    try:
        subprocess.run(
            [binary, "-f", str(output_path), "-q", "start"],
            check=True,
            capture_output=True,
            text=True,
        )
    except subprocess.CalledProcessError as exc:  # noqa: PERF203
        raise CameraControlError(f"Failed to start audio recording: {exc.stderr}") from exc

    if duration_seconds is not None and duration_seconds > 0:
        import time

        time.sleep(duration_seconds)

    # Stop recording.
    try:
        subprocess.run(
            [binary, "-q", "stop"],
            check=True,
            capture_output=True,
            text=True,
        )
    except subprocess.CalledProcessError as exc:  # noqa: PERF203
        raise CameraControlError(f"Failed to stop audio recording: {exc.stderr}") from exc


__all__ = ["CameraControlError", "take_photo", "record_video", "record_audio"]
