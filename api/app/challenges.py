# api/app/challenges.py
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.ai import AIError, generate_quiz
from app.auth import get_current_user
from app.database import get_db
from app.models import Challenge, Question, User
from app.schemas import ChallengeGenerate, ChallengeSummary

router = APIRouter(prefix="/challenges", tags=["challenges"])

# Letters and numbers that are easy to read aloud (no 0/O or 1/I/L)
JOIN_CODE_ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"
JOIN_CODE_LENGTH = 6

# Each AI challenge costs a little money, so one person can't make unlimited ones
DAILY_LIMIT = 20


def new_join_code() -> str:
    return "".join(secrets.choice(JOIN_CODE_ALPHABET) for _ in range(JOIN_CODE_LENGTH))


@router.post("/generate", response_model=ChallengeSummary, status_code=status.HTTP_201_CREATED)
def generate_challenge(
    data: ChallengeGenerate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Have the AI write a challenge about a topic. You must be logged in.
    The answers are saved on the server and are not sent back."""
    one_day_ago = datetime.now(timezone.utc) - timedelta(days=1)
    made_today = db.scalar(
        select(func.count())
        .select_from(Challenge)
        .where(Challenge.owner_id == user.id, Challenge.created_at >= one_day_ago)
    )
    if made_today >= DAILY_LIMIT:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"You've reached today's limit of {DAILY_LIMIT} challenges. Come back tomorrow.",
        )

    owner_id = user.id
    # Let go of the database while we wait for the AI, which can take a while
    db.rollback()

    try:
        title, questions = generate_quiz(data.topic, data.question_count, data.difficulty)
    except AIError as error:
        raise HTTPException(status_code=error.status_code, detail=error.message)

    # Try a few times in case the random join code is already used
    for _ in range(5):
        challenge = Challenge(
            owner_id=owner_id,
            title=title,
            duration_seconds=data.duration_seconds,
            join_code=new_join_code(),
            questions=[
                Question(
                    position=position,
                    text=question.text,
                    options=question.options,
                    correct_index=question.correct_index,
                )
                for position, question in enumerate(questions)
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
        detail="Couldn't save the challenge. Try again.",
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