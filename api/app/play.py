# api/app/play.py
import math
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.database import get_db
from app.models import Challenge, Participant, User
from app.schemas import JoinRequest, LobbyOut

router = APIRouter(prefix="/play", tags=["play"])

MAX_PLAYERS = 100


def find_challenge(code: str, db: Session) -> Challenge:
    challenge = db.scalar(select(Challenge).where(Challenge.join_code == code.upper()))
    if challenge is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="No challenge has that code."
        )
    return challenge


def is_player(challenge: Challenge, user: User) -> bool:
    return any(participant.user_id == user.id for participant in challenge.participants)


def describe(challenge: Challenge, user: User) -> LobbyOut:
    """Build the waiting-room view of a challenge for one person."""
    current_status = challenge.status
    seconds_left = None
    if challenge.status == "live" and challenge.started_at is not None:
        elapsed = (datetime.now(timezone.utc) - challenge.started_at).total_seconds()
        seconds_left = max(0, math.ceil(challenge.duration_seconds - elapsed))
        if seconds_left == 0:
            current_status = "finished"

    return LobbyOut(
        title=challenge.title,
        join_code=challenge.join_code,
        status=current_status,
        duration_seconds=challenge.duration_seconds,
        question_count=challenge.question_count,
        host=challenge.owner.username,
        is_host=challenge.owner_id == user.id,
        players=[participant.user.username for participant in challenge.participants],
        seconds_left=seconds_left,
    )


@router.post("/join", response_model=LobbyOut)
def join(
    data: JoinRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Join a challenge with its code. Joining twice is fine."""
    challenge = find_challenge(data.code, db)

    if not is_player(challenge, user):
        if challenge.status != "draft":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This challenge has already started.",
            )
        if len(challenge.participants) >= MAX_PLAYERS:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT, detail="This challenge is full."
            )
        db.add(Participant(challenge_id=challenge.id, user_id=user.id))
        try:
            db.commit()
        except IntegrityError:
            # They joined from two tabs at the same moment. They're in, so carry on.
            db.rollback()
        db.refresh(challenge)

    return describe(challenge, user)


@router.get("/{code}", response_model=LobbyOut)
def lobby(
    code: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """See who is in the waiting room. Only people who joined can look."""
    challenge = find_challenge(code, db)
    if not is_player(challenge, user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Join this challenge first."
        )
    return describe(challenge, user)


@router.post("/{code}/start", response_model=LobbyOut)
def start(
    code: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Start the timer for everyone. Only the host can do this, and only once."""
    challenge = find_challenge(code, db)
    if challenge.owner_id != user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Only the host can start the challenge."
        )
    if challenge.status != "draft":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="This challenge has already started."
        )

    challenge.status = "live"
    challenge.started_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(challenge)
    return describe(challenge, user)