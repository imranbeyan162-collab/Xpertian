# api/app/clock.py
"""The referee's clock. One place decides whether a challenge is waiting, live, or finished."""

import math
from datetime import datetime, timezone


def clock(challenge) -> tuple[str, int | None]:
    """Work out the real status and the seconds left. The server is the only referee.

    Returns ("draft", None) before the start, ("live", seconds) while it runs,
    and ("finished", 0) once time is up or everyone has answered everything."""
    if challenge.status != "live" or challenge.started_at is None:
        return challenge.status, None

    elapsed = (datetime.now(timezone.utc) - challenge.started_at).total_seconds()
    seconds_left = max(0, math.ceil(challenge.duration_seconds - elapsed))

    total = len(challenge.questions)
    everyone_done = (
        total > 0
        and len(challenge.participants) > 0
        and all(len(participant.answers) >= total for participant in challenge.participants)
    )
    if seconds_left == 0 or everyone_done:
        return "finished", 0
    return "live", seconds_left


def phase_of(challenge) -> str:
    """The same answer in plain words for lists: "waiting", "live" or "finished"."""
    current_status, _ = clock(challenge)
    return "waiting" if current_status == "draft" else current_status
