"""Windows/Mac laptop control and automation for JARVIS.

This module provides a thin abstraction over common desktop automation
capabilities using cross‑platform Python libraries where possible:

* Application open/close
* File create/read/edit/delete
* Browser automation (open URL, search)
* Screenshot capture and basic screen recording
* Volume and brightness control (best‑effort, OS‑specific)
* System monitoring (CPU, RAM, battery)

Functions are designed to be simple building blocks for higher‑level agents.
They raise :class:`LaptopControlError` with clear messages when an operation
is not available on the current platform or required dependencies are missing.
"""

from __future__ import annotations

import os
import platform
import shutil
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional

try:
    import pyautogui  # type: ignore
except Exception:  # noqa: BLE001
    pyautogui = None  # type: ignore[assignment]

try:
    import psutil  # type: ignore
except Exception:  # noqa: BLE001
    psutil = None  # type: ignore[assignment]


class LaptopControlError(RuntimeError):
    """Raised when a laptop control operation fails."""


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _require_pyautogui() -> None:
    if pyautogui is None:
        raise LaptopControlError(
            "pyautogui is required for this operation. Install it with `pip install pyautogui`."
        )


def _require_psutil() -> None:
    if psutil is None:
        raise LaptopControlError(
            "psutil is required for this operation. Install it with `pip install psutil`."
        )


def _current_os() -> str:
    return platform.system().lower()


# ---------------------------------------------------------------------------
# Application control
# ---------------------------------------------------------------------------


def open_application(command: str) -> None:
    """Open an application by shell command or path."""
    if not command:
        raise LaptopControlError("Application command/path is required.")
    try:
        if _current_os() == "windows":
            os.startfile(command)  # type: ignore[attr-defined]
        else:
            subprocess.Popen(command.split())  # noqa: S603
    except Exception as exc:  # noqa: BLE001
        raise LaptopControlError(f"Failed to open application '{command}': {exc}") from exc


def close_application_by_name(name: str) -> None:
    """Best-effort process kill by executable name using psutil."""
    _require_psutil()
    if not name:
        raise LaptopControlError("Process name is required to close an application.")

    found = False
    for proc in psutil.process_iter(attrs=["name"]):
        try:
            if proc.info["name"] and name.lower() in proc.info["name"].lower():
                proc.terminate()
                found = True
        except Exception:
            continue

    if not found:
        raise LaptopControlError(f"No running process found matching '{name}'.")


# ---------------------------------------------------------------------------
# File operations
# ---------------------------------------------------------------------------


def create_file(path: Path, content: str = "") -> None:
    path = path.expanduser()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def read_file(path: Path) -> str:
    path = path.expanduser()
    if not path.exists():
        raise LaptopControlError(f"File does not exist: {path}")
    return path.read_text(encoding="utf-8")


def append_to_file(path: Path, content: str) -> None:
    path = path.expanduser()
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(content)


def delete_file(path: Path) -> None:
    path = path.expanduser()
    if not path.exists():
        return
    if path.is_file():
        path.unlink()
    elif path.is_dir():
        shutil.rmtree(path)


# ---------------------------------------------------------------------------
# Browser automation
# ---------------------------------------------------------------------------


def open_url(url: str) -> None:
    """Open a URL in the default browser."""
    import webbrowser

    if not url:
        raise LaptopControlError("URL is required.")
    if not webbrowser.open(url):
        raise LaptopControlError(f"Failed to open URL: {url}")


def search_web(query: str, engine: str = "https://www.google.com/search?q=") -> None:
    """Open a search query in the default browser."""
    import urllib.parse

    if not query:
        raise LaptopControlError("Search query is required.")
    encoded = urllib.parse.quote_plus(query)
    open_url(f"{engine}{encoded}")


# ---------------------------------------------------------------------------
# Screenshot and basic screen recording
# ---------------------------------------------------------------------------


def take_screenshot(output_path: Path) -> None:
    """Capture a screenshot and save it as an image file."""
    _require_pyautogui()
    output_path = output_path.expanduser()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    img = pyautogui.screenshot()
    img.save(output_path)


def record_screen_gif(output_path: Path, duration_seconds: int = 5, fps: int = 4) -> None:
    """Very simple screen recording: capture frames and save as animated GIF.

    This avoids OS-specific screen recorder tooling, at the cost of heavier
    CPU usage and modest frame rate.
    """
    _require_pyautogui()
    try:
        import imageio  # type: ignore
    except Exception as exc:  # noqa: BLE001
        raise LaptopControlError(
            "imageio is required for GIF screen recording. Install with `pip install imageio`."
        ) from exc

    output_path = output_path.expanduser()
    output_path.parent.mkdir(parents=True, exist_ok=True)

    frames: List = []
    interval = 1.0 / max(1, fps)
    end_time = time.time() + max(1, duration_seconds)

    while time.time() < end_time:
        frame = pyautogui.screenshot()
        frames.append(frame)
        time.sleep(interval)

    imageio.mimsave(output_path, frames, format="GIF", duration=interval)


# ---------------------------------------------------------------------------
# Volume and brightness control
# ---------------------------------------------------------------------------


def set_volume(percent: int) -> None:
    """Best-effort master volume control for Windows/macOS."""
    percent = max(0, min(100, percent))
    system = _current_os()

    if system == "windows":
        # Use nircmd or similar if available; otherwise raise.
        nircmd = shutil.which("nircmd.exe")
        if not nircmd:
            raise LaptopControlError(
                "Volume control on Windows requires an external tool like 'nircmd'. "
                "Install it and ensure it is on PATH."
            )
        level = int(percent * 655.35)  # 0–65535
        try:
            subprocess.run([nircmd, "setsysvolume", str(level)], check=True)  # noqa: S603
        except subprocess.CalledProcessError as exc:  # noqa: PERF203
            raise LaptopControlError(f"Failed to set Windows volume: {exc}") from exc
    elif system == "darwin":
        # macOS: use AppleScript.
        try:
            subprocess.run(
                [
                    "osascript",
                    "-e",
                    f"set volume output volume {percent}",
                ],
                check=True,
            )
        except subprocess.CalledProcessError as exc:  # noqa: PERF203
            raise LaptopControlError(f"Failed to set macOS volume: {exc}") from exc
    else:
        raise LaptopControlError("Volume control not implemented for this OS.")


def set_brightness(percent: int) -> None:
    """Best-effort brightness control for Windows/macOS."""
    percent = max(0, min(100, percent))
    system = _current_os()

    if system == "windows":
        # Suggest using external tools; direct control requires admin/Win32 APIs.
        raise LaptopControlError(
            "Brightness control on Windows is not implemented. Consider integrating 'screenbrightness' or WMI."
        )
    elif system == "darwin":
        # Use `brightness` CLI if available.
        brightness_bin = shutil.which("brightness")
        if not brightness_bin:
            raise LaptopControlError(
                "macOS brightness control requires the 'brightness' CLI. "
                "Install it (e.g. via Homebrew: `brew install brightness`)."
            )
        value = percent / 100.0
        try:
            subprocess.run([brightness_bin, str(value)], check=True)  # noqa: S603
        except subprocess.CalledProcessError as exc:  # noqa: PERF203
            raise LaptopControlError(f"Failed to set macOS brightness: {exc}") from exc
    else:
        raise LaptopControlError("Brightness control not implemented for this OS.")


# ---------------------------------------------------------------------------
# System monitoring
# ---------------------------------------------------------------------------


@dataclass
class SystemStatus:
    cpu_percent: float
    ram_percent: float
    total_ram_gb: float
    battery_percent: Optional[float]
    battery_plugged: Optional[bool]


def get_system_status() -> SystemStatus:
    """Return basic CPU, RAM, and battery statistics."""
    _require_psutil()

    cpu = psutil.cpu_percent(interval=0.5)
    vm = psutil.virtual_memory()
    total_ram_gb = vm.total / (1024 ** 3)

    battery_info = psutil.sensors_battery()
    if battery_info is None:
        battery_percent = None
        battery_plugged = None
    else:
        battery_percent = float(battery_info.percent)
        battery_plugged = bool(battery_info.power_plugged)

    return SystemStatus(
        cpu_percent=float(cpu),
        ram_percent=float(vm.percent),
        total_ram_gb=float(total_ram_gb),
        battery_percent=battery_percent,
        battery_plugged=battery_plugged,
    )


__all__ = [
    "LaptopControlError",
    "open_application",
    "close_application_by_name",
    "create_file",
    "read_file",
    "append_to_file",
    "delete_file",
    "open_url",
    "search_web",
    "take_screenshot",
    "record_screen_gif",
    "set_volume",
    "set_brightness",
    "SystemStatus",
    "get_system_status",
]
