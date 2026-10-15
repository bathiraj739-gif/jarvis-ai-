"""System-level controls for Android via Termux.

Includes WiFi, Bluetooth, volume, brightness, and flashlight toggles.
"""

from __future__ import annotations

import json
import shutil
import subprocess
from typing import Literal, Optional


class SystemControlError(RuntimeError):
    """Raised when system control actions fail."""


def _ensure_binary(name: str) -> str:
    path = shutil.which(name)
    if not path:
        raise SystemControlError(
            f"Required command '{name}' not found. Ensure Termux and termux-api are installed."
        )
    return path


def _run_cmd(args: list[str]) -> subprocess.CompletedProcess:
    binary = _ensure_binary(args[0])
    try:
        return subprocess.run(
            [binary, *args[1:]],
            check=True,
            capture_output=True,
            text=True,
        )
    except subprocess.CalledProcessError as exc:  # noqa: PERF203
        raise SystemControlError(
            f"Command '{' '.join(args)}' failed with code {exc.returncode}: {exc.stderr}"
        ) from exc


def set_wifi(enabled: bool) -> None:
    """Toggle WiFi using `termux-wifi-enable`."""
    _run_cmd(["termux-wifi-enable", "true" if enabled else "false"])


def wifi_status() -> dict:
    """Return WiFi connection info via `termux-wifi-connectioninfo`."""
    proc = _run_cmd(["termux-wifi-connectioninfo"])
    try:
        return json.loads(proc.stdout or "{}")
    except json.JSONDecodeError as exc:  # noqa: PERF203
        raise SystemControlError(f"Invalid JSON from termux-wifi-connectioninfo: {exc}") from exc


def set_bluetooth(enabled: bool) -> None:
    """Toggle Bluetooth if `termux-bluetooth-enable` is available."""
    binary = shutil.which("termux-bluetooth-enable")
    if not binary:
        raise SystemControlError(
            "termux-bluetooth-enable not found. Install or update termux-api for Bluetooth control."
        )
    try:
        subprocess.run(
            [binary, "true" if enabled else "false"],
            check=True,
            capture_output=True,
            text=True,
        )
    except subprocess.CalledProcessError as exc:  # noqa: PERF203
        raise SystemControlError(f"Bluetooth toggle failed: {exc.stderr}") from exc


def set_flashlight(enabled: bool) -> None:
    """Toggle flashlight using `termux-torch`."""
    _run_cmd(["termux-torch", "on" if enabled else "off"])


def set_brightness(percent: int) -> None:
    """Set screen brightness (0–255) via `termux-brightness`."""
    value = max(0, min(255, percent))
    _run_cmd(["termux-brightness", str(value)])


def set_volume(stream: Literal["music", "alarm", "ring", "notification"], level: int) -> None:
    """Adjust volume for a given audio stream via `termux-volume`."""
    value = max(0, min(15, level))
    _run_cmd(["termux-volume", stream, str(value)])


__all__ = [
    "SystemControlError",
    "set_wifi",
    "wifi_status",
    "set_bluetooth",
    "set_flashlight",
    "set_brightness",
    "set_volume",
]
