import base64
import httpx

from datetime import datetime
from django.conf import settings


def get_zoom_access_token() -> str:
    credentials = f"{settings.ZOOM_CLIENT_ID}:{settings.ZOOM_CLIENT_SECRET}"
    encoded = base64.b64encode(credentials.encode()).decode()

    url = "https://zoom.us/oauth/token"

    response = httpx.post(
        url,
        params={
            "grant_type": "account_credentials",
            "account_id": settings.ZOOM_ACCOUNT_ID,
        },
        headers={
            "Authorization": f"Basic {encoded}",
        },
        timeout=10
    )

    response.raise_for_status()

    return response.json()["access_token"]


def create_zoom_meeting(topic: str, starts_at: datetime, duration: int = 60) -> dict:
    token = get_zoom_access_token()

    payload = {
        "topic": topic,
        "type": 2,  # scheduled meeting
        "start_time": starts_at.isoformat(),
        "duration": duration,
        "settings": {
            "join_before_host": False,
            "waiting_room": True,
        },
    }

    response = httpx.post(
        "https://api.zoom.us/v2/users/me/meetings",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        },
        json=payload,
        timeout=10,
    )

    response.raise_for_status()
    return response.json()

