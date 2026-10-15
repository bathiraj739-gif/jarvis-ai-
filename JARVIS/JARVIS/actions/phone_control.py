"""Android phone control actions for calls, SMS, WhatsApp, etc.

This module is designed for JARVIS running inside Termux on Android with
the `termux-api` package installed. It shells out to the official
`termux-*` commands via :mod:`subprocess`.

On non-Android platforms, or when Termux is not available, the functions
fail fast with a clear exception so higher-level agents can fall back or
report an informative error to the user.
"""

from __future__ import annotations

import json
import shutil
import subprocess
from dataclasses import dataclass
from typing import List, Optional


class PhoneControlError(RuntimeError):
    """Raised when Termux-based phone control fails."""


def _ensure_termux_binary(name: str) -> str:
    path = shutil.which(name)
    if not path:
        raise PhoneControlError(
            f"Required Termux API command '{name}' not found. "
            "Ensure you are running inside Termux on Android and have "
            "installed the 'termux-api' package."
        )
    return path


def _run_termux_cmd(args: List[str]) -> subprocess.CompletedProcess:
    binary = _ensure_termux_binary(args[0])
    try:
        proc = subprocess.run(
            [binary, *args[1:]],
            check=True,
            capture_output=True,
            text=True,
        )
        return proc
    except subprocess.CalledProcessError as exc:  # noqa: PERF203
        raise PhoneControlError(
            f"Command '{' '.join(args)}' failed with code {exc.returncode}: {exc.stderr}"
        ) from exc


def make_call(phone_number: str) -> None:
    """Initiate a phone call using `termux-telephony-call`."""
    if not phone_number:
        raise PhoneControlError("Phone number is required to place a call.")
    _run_termux_cmd(["termux-telephony-call", phone_number])


def send_sms(phone_number: str, message: str) -> None:
    """Send an SMS using `termux-sms-send`."""
    if not phone_number:
        raise PhoneControlError("Phone number is required to send SMS.")
    if not message:
        raise PhoneControlError("Message text is required to send SMS.")
    _run_termux_cmd(["termux-sms-send", "-n", phone_number, message])


def send_whatsapp_message(phone_number: str, message: str) -> None:
    """Open WhatsApp conversation via Android am start URI.

    There is no dedicated Termux API for WhatsApp, so we use Android's
    activity manager. This launches the chat UI pre-filled; it does not
    silently send messages.
    """
    if not phone_number:
        raise PhoneControlError("Phone number is required to open WhatsApp chat.")
    if not message:
        raise PhoneControlError("Message text is required to open WhatsApp chat.")

    am = shutil.which("am")
    if not am:
        raise PhoneControlError(
            "Android 'am' command not found. This feature requires Termux on Android."
        )

    uri = f"smsto:{phone_number}"
    try:
        subprocess.run(
            [
                am,
                "start",
                "-a",
                "android.intent.action.SENDTO",
                "-d",
                uri,
                "--es",
                "sms_body",
                message,
                "-t",
                "text/plain",
            ],
            check=True,
            capture_output=True,
            text=True,
        )
    except subprocess.CalledProcessError as exc:  # noqa: PERF203
        raise PhoneControlError(f"Failed to open WhatsApp chat: {exc.stderr}") from exc


def get_telephony_info() -> dict:
    """Return basic telephony info via `termux-telephony-deviceinfo`."""
    proc = _run_termux_cmd(["termux-telephony-deviceinfo"])
    try:
        return json.loads(proc.stdout or "{}")
    except json.JSONDecodeError as exc:  # noqa: PERF203
        raise PhoneControlError(f"Invalid JSON from termux-telephony-deviceinfo: {exc}") from exc


__all__ = [
    "PhoneControlError",
    "make_call",
    "send_sms",
    "send_whatsapp_message",
    "get_telephony_info",
]
