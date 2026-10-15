"""Google Calendar integration for JARVIS."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import List, Optional

from google.auth.transport.requests import Request  # type: ignore
from google.oauth2.credentials import Credentials  # type: ignore
from google_auth_oauthlib.flow import InstalledAppFlow  # type: ignore
from googleapiclient.discovery import build  # type: ignore


class CalendarError(RuntimeError):
    """Raised when Calendar operations fail."""


SCOPES = ["https://www.googleapis.com/auth/calendar"]


def _get_credentials(config_dir: Optional[Path] = None) -> Credentials:
    base = config_dir or Path(".")
    token_path = base / "calendar_token.json"
    creds_path = base / "calendar_credentials.json"

    creds: Optional[Credentials] = None
    if token_path.exists():
        creds = Credentials.from_authorized_user_file(str(token_path), SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not creds_path.exists():
                raise CalendarError(
                    f"Calendar credentials file not found at {creds_path}. "
                    "Follow the Google Calendar API Python quickstart to set this up."
                )
            flow = InstalledAppFlow.from_client_secrets_file(str(creds_path), SCOPES)
            creds = flow.run_local_server(port=0)
        token_path.write_text(creds.to_json(), encoding="utf-8")

    return creds


@dataclass
class CalendarEvent:
    id: str
    summary: str
    start: str
    end: str


def create_event(
    summary: str,
    start_iso: str,
    end_iso: str,
    description: str | None = None,
    location: str | None = None,
    attendees: Optional[List[str]] = None,
    config_dir: Optional[Path] = None,
    calendar_id: str = "primary",
) -> CalendarEvent:
    """Create a calendar event with ISO8601 start/end datetimes."""
    if not summary:
        raise CalendarError("Event summary is required.")

    creds = _get_credentials(config_dir=config_dir)
    service = build("calendar", "v3", credentials=creds)

    event_body: dict = {
        "summary": summary,
        "start": {"dateTime": start_iso},
        "end": {"dateTime": end_iso},
    }
    if description:
        event_body["description"] = description
    if location:
        event_body["location"] = location
    if attendees:
        event_body["attendees"] = [{"email": a} for a in attendees]

    try:
        created = service.events().insert(calendarId=calendar_id, body=event_body).execute()
    except Exception as exc:  # noqa: BLE001
        raise CalendarError(f"Failed to create calendar event: {exc}") from exc

    return CalendarEvent(
        id=str(created.get("id", "")),
        summary=str(created.get("summary", "")),
        start=str((created.get("start") or {}).get("dateTime", start_iso)),
        end=str((created.get("end") or {}).get("dateTime", end_iso)),
    )


__all__ = ["CalendarError", "CalendarEvent", "create_event"]
