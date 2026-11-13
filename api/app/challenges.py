import secrets
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.auth import get_current_user
from app.database import get_db
from app.models import Challenge, Question, User
from app.schemas import ChallengeCreate, ChallengeOut, ChallengeSummary

router = APIRouter(prefix="/challenges", tags=["challenges"])

# Letters and numbers that are easy to read aloud (no 0/O or 1/I/L)
JOIN_CODE_ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"
JOIN_CODE_LENGTH = 6


def new_join_code() -> str:
    return "".join(secrets.choice(JOIN_CODE_ALPHABET) for _ in range(JOIN_CODE_LENGTH))


@router.post("", response_model=ChallengeOut, status_code=status.HTTP_201_CREATED)
def create_challenge(
    data: ChallengeCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Create a challenge with its questions. You must be logged in."""
    # Try a few times in case the random join code is already used
    for _ in range(5):
        challenge = Challenge(
            owner_id=user.id,
            title=data.title,
            duration_seconds=data.duration_seconds,
            join_code=new_join_code(),
            questions=[
                Question(
                    position=position,
                    text=question.text,
                    options=question.options,
                    correct_index=question.correct_index,
                )
                for position, question in enumerate(data.questions)
            ],
        )
        db.add(challenge)
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            continue
        db.refresh(challenge)
        return challenge

    raise HTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        detail="Couldn't create the challenge. Try again.",
    )


@router.get("/mine", response_model=list[ChallengeSummary])
def my_challenges(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List the challenges you created, newest first."""
    return db.scalars(
        select(Challenge)
        .where(Challenge.owner_id == user.id)
        .options(selectinload(Challenge.questions))
        .order_by(Challenge.created_at.desc())
        .limit(100)
    ).all()


@router.get("/{challenge_id}", response_model=ChallengeOut)
def get_challenge(
    challenge_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Open one of your own challenges, with its answers."""
    challenge = db.get(Challenge, challenge_id)
    # Same answer for "doesn't exist" and "isn't yours", so nobody can snoop
    if challenge is None or challenge.owner_id != user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Challenge not found.")
    return challenge