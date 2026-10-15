"""Open and close apps on Android (Termux) and desktop.

For Step 8 we focus on Termux + Android via the `termux-api` tool and the
Android activity manager (`am`). Desktop support can be layered on later.
"""

from __future__ import annotations

import shutil
import subprocess
from typing import Optional


class AppControlError(RuntimeError):
    """Raised when app control fails."""


def _ensure_binary(name: str) -> str:
    path = shutil.which(name)
    if not path:
        raise AppControlError(
            f"Required command '{name}' not found. On Android, ensure Termux and termux-api are installed."
        )
    return path


def open_url(url: str) -> None:
    """Open a URL using `termux-open-url` if available."""
    if not url:
        raise AppControlError("URL is required.")
    binary = _ensure_binary("termux-open-url")
    try:
        subprocess.run([binary, url], check=True, capture_output=True, text=True)
    except subprocess.CalledProcessError as exc:  # noqa: PERF203
        raise AppControlError(f"Failed to open URL: {exc.stderr}") from exc


def open_app(package_name: str) -> None:
    """Launch an Android app by package name using `am start`."""
    if not package_name:
        raise AppControlError("Package name is required to open an app.")
    am = _ensure_binary("am")
    try:
        subprocess.run(
            [am, "start", "-n", f"{package_name}/.MainActivity"],
            check=True,
            capture_output=True,
            text=True,
        )
    except subprocess.CalledProcessError as exc:  # noqa: PERF203
        raise AppControlError(f"Failed to start app {package_name}: {exc.stderr}") from exc


def close_app(package_name: str) -> None:
    """Force-stop an Android app by package name using `am force-stop`."""
    if not package_name:
        raise AppControlError("Package name is required to close an app.")
    am = _ensure_binary("am")
    try:
        subprocess.run(
            [am, "force-stop", package_name],
            check=True,
            capture_output=True,
            text=True,
        )
    except subprocess.CalledProcessError as exc:  # noqa: PERF203
        raise AppControlError(f"Failed to force-stop app {package_name}: {exc.stderr}") from exc


__all__ = ["AppControlError", "open_url", "open_app", "close_app"]
