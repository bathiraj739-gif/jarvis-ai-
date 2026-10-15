"""Email sending and management using Gmail API.

This module assumes OAuth credentials are configured in a `credentials.json`
file and token storage handled in `token.json`, following the official
Gmail API Python quickstart. It focuses on a simple send-email helper.
"""

from __future__ import annotations

import base64
from email.mime.text import MIMEText
from pathlib import Path
from typing import List, Optional

from google.auth.transport.requests import Request  # type: ignore
from google.oauth2.credentials import Credentials  # type: ignore
from google_auth_oauthlib.flow import InstalledAppFlow  # type: ignore
from googleapiclient.discovery import build  # type: ignore


class EmailError(RuntimeError):
    """Raised when Gmail operations fail."""


SCOPES = ["https://www.googleapis.com/auth/gmail.send"]


def _get_credentials(config_dir: Optional[Path] = None) -> Credentials:
    """Load or obtain user credentials for Gmail API."""
    base = config_dir or Path(".")
    token_path = base / "token.json"
    creds_path = base / "credentials.json"

    creds: Optional[Credentials] = None
    if token_path.exists():
        creds = Credentials.from_authorized_user_file(str(token_path), SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not creds_path.exists():
                raise EmailError(
                    f"Gmail credentials.json not found at {creds_path}. "
                    "Follow the Gmail API Python quickstart to set this up."
                )
            flow = InstalledAppFlow.from_client_secrets_file(str(creds_path), SCOPES)
            creds = flow.run_local_server(port=0)
        token_path.write_text(creds.to_json(), encoding="utf-8")

    return creds


def send_email(
    to_address: str,
    subject: str,
    body: str,
    from_address: Optional[str] = None,
    config_dir: Optional[Path] = None,
) -> None:
    """Send a simple text email via Gmail API."""
    if not to_address:
        raise EmailError("Recipient email address is required.")
    if not subject:
        raise EmailError("Email subject is required.")

    creds = _get_credentials(config_dir=config_dir)

    service = build("gmail", "v1", credentials=creds)

    message = MIMEText(body)
    message["to"] = to_address
    if from_address:
        message["from"] = from_address
    message["subject"] = subject

    encoded_message = base64.urlsafe_b64encode(message.as_bytes()).decode()
    body_obj = {"raw": encoded_message}

    try:
        service.users().messages().send(userId="me", body=body_obj).execute()
    except Exception as exc:  # noqa: BLE001
        raise EmailError(f"Gmail send failed: {exc}") from exc


__all__ = ["EmailError", "send_email"]
