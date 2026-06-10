import datetime
import os.path
from typing import Optional

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from backend.config import settings

SCOPES = ["https://www.googleapis.com/auth/calendar.events"]


def _get_credentials_path() -> str:
    return settings.google_credentials_path or "credentials/google_calendar.json"


def _get_token_path() -> str:
    return "credentials/token.json"


def _get_service():
    creds = None
    creds_path = _get_credentials_path()
    token_path = _get_token_path()

    if not os.path.exists(creds_path):
        return None

    if os.path.exists(token_path):
        creds = Credentials.from_authorized_user_file(token_path, SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(creds_path, SCOPES)
            creds = flow.run_local_server(port=0)
        os.makedirs(os.path.dirname(token_path), exist_ok=True)
        with open(token_path, "w") as token:
            token.write(creds.to_json())

    return build("calendar", "v3", credentials=creds)


def create_calendar_event(
    summary: str,
    description: str,
    start_time: str,
    end_time: str,
    timezone: str = "Asia/Riyadh",
) -> Optional[str]:
    service = _get_service()
    if not service:
        return None

    event = {
        "summary": summary,
        "description": description,
        "start": {
            "dateTime": start_time,
            "timeZone": timezone,
        },
        "end": {
            "dateTime": end_time,
            "timeZone": timezone,
        },
    }

    try:
        event_result = service.events().insert(calendarId="primary", body=event).execute()
        return event_result.get("id")
    except HttpError:
        return None


def delete_calendar_event(event_id: str) -> bool:
    service = _get_service()
    if not service or not event_id:
        return False

    try:
        service.events().delete(calendarId="primary", eventId=event_id).execute()
        return True
    except HttpError:
        return False
