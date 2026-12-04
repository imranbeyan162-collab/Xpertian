# api/app/voice.py
"""Voice rooms. We don't carry the sound ourselves: a service called LiveKit does.
Our job is to hand out a short-lived pass that lets one person into one voice room."""

import os
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import HTTPException, status

from app.models import User

# A pass is only used at the moment of connecting, so it can expire quickly
PASS_LIFETIME = timedelta(minutes=5)


def make_voice_pass(room_name: str, user: User) -> tuple[str, str]:
    """Return the voice server's address and a pass for this person and room."""
    url = os.getenv("LIVEKIT_URL", "")
    api_key = os.getenv("LIVEKIT_API_KEY", "")
    api_secret = os.getenv("LIVEKIT_API_SECRET", "")
    if not (url and api_key and api_secret):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Voice isn't set up yet.",
        )

    now = datetime.now(timezone.utc)
    claims = {
        "iss": api_key,
        # Who this is: the username, which the other players already see.
        # Never the email, so nothing private leaves our server.
        "sub": user.username,
        "name": user.display_name or user.username,
        "nbf": now - timedelta(seconds=10),
        "exp": now + PASS_LIFETIME,
        "video": {
            "room": room_name,
            "roomJoin": True,
            "canSubscribe": True,
            "canPublish": True,
            # Microphone only: no camera and no screen sharing
            "canPublishSources": ["microphone"],
            "canPublishData": False,
        },
    }
    return url, jwt.encode(claims, api_secret, algorithm="HS256")
