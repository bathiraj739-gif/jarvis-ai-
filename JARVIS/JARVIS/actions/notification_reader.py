"""Read and reply to notifications for Android via Termux."""

from __future__ import annotations

import json
import shutil
import subprocess
from dataclasses import dataclass
from typing import List, Optional


class NotificationError(RuntimeError):
    """Raised when notification operations fail."""


def _ensure_binary(name: str) -> str:
    path = shutil.which(name)
    if not path:
        raise NotificationError(
            f"Required command '{name}' not found. Ensure Termux and termux-api are installed."
        )
    return path


@dataclass
class Notification:
    id: int
    package: str
    title: str
    content: str
    when: Optional[int] = None


def list_notifications() -> List[Notification]:
    """Return active notifications via `termux-notification-list`."""
    binary = _ensure_binary("termux-notification-list")
    try:
        proc = subprocess.run(
            [binary],
            check=True,
            capture_output=True,
            text=True,
        )
    except subprocess.CalledProcessError as exc:  # noqa: PERF203
        raise NotificationError(f"Failed to list notifications: {exc.stderr}") from exc

    try:
        data = json.loads(proc.stdout or "[]")
    except json.JSONDecodeError as exc:  # noqa: PERF203
        raise NotificationError(f"Invalid JSON from termux-notification-list: {exc}") from exc

    notifications: List[Notification] = []
    for obj in data:
        try:
            notifications.append(
                Notification(
                    id=int(obj.get("id", -1)),
                    package=str(obj.get("packageName", "")),
                    title=str(obj.get("title", "")),
                    content=str(obj.get("content", "")),
                    when=obj.get("when"),
                )
            )
        except Exception:
            continue
    return notifications


def dismiss_notification(notification_id: int) -> None:
    """Dismiss a notification via `termux-notification-remove`."""
    binary = _ensure_binary("termux-notification-remove")
    try:
        subprocess.run(
            [binary, str(notification_id)],
            check=True,
            capture_output=True,
            text=True,
        )
    except subprocess.CalledProcessError as exc:  # noqa: PERF203
        raise NotificationError(f"Failed to remove notification {notification_id}: {exc.stderr}") from exc


__all__ = ["NotificationError", "Notification", "list_notifications", "dismiss_notification"]
