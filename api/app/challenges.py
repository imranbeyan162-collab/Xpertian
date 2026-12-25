# api/app/challenges.py
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.ai import AIError, generate_quiz, is_ready
from app.auth import get_current_user
from app.bank import level_for, usual_seconds
from app.clock import seconds_to_choose
from app.database import get_db
from app.fields import TOPICS, topic_name
from app.models import Challenge, Participant, Question, User
from app.points import scores_of
from app.schemas import ChallengeFromBank, ChallengeGenerate, ChallengeSummary

router = APIRouter(prefix="/challenges", tags=["challenges"])

# Letters and numbers that are easy to read aloud (no 0/O or 1/I/L)
JOIN_CODE_ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"
JOIN_CODE_LENGTH = 6

# Each AI challenge costs a little money, so one person can't make unlimited ones
DAILY_LIMIT = 20
# Our own questions are free, so people can play all day. This only stops a runaway script.
BANK_DAILY_LIMIT = 300


def difficulty_for(level: int) -> str:
    """How hard the AI should make its questions for someone at this level."""
    return "easy" if level <= 3 else "medium" if level <= 7 else "hard"


def new_join_code() -> str:
    return "".join(secrets.choice(JOIN_CODE_ALPHABET) for _ in range(JOIN_CODE_LENGTH))


def check_daily_limit(db: Session, user: User, from_bank: bool = False) -> None:
    one_day_ago = datetime.now(timezone.utc) - timedelta(days=1)
    made_today = db.scalar(
        select(func.count())
        .select_from(Challenge)
        .where(
            Challenge.owner_id == user.id,
            Challenge.created_at >= one_day_ago,
            Challenge.source == "bank" if from_bank else Challenge.source != "bank",
        )
    )
    limit = BANK_DAILY_LIMIT if from_bank else DAILY_LIMIT
    if made_today >= limit:
        kind = "challenges" if from_bank else "AI challenges"
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"You've reached today's limit of {limit} {kind}. Come back tomorrow.",
        )


def save_challenge(
    db: Session,
    owner_id,
    title: str,
    duration_seconds: int,
    questions: list[Question],
    field: str = "",
    source: str = "topic",
    planned_count: int = 0,
) -> Challenge:
    # Try a few times in case the random join code is already used
    for _ in range(5):
        challenge = Challenge(
            owner_id=owner_id,
            title=title,
            duration_seconds=duration_seconds,
            join_code=new_join_code(),
            field=field,
            source=source,
            planned_count=planned_count,
            questions=questions,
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


@router.post("/from-bank", response_model=ChallengeSummary, status_code=status.HTTP_201_CREATED)
def challenge_from_bank(
    data: ChallengeFromBank,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Set up a challenge with our own questions. They're picked at the start, because only then do we know
    who is playing, what level they are and what they have seen before."""
    check_daily_limit(db, user, from_bank=True)
    # Only a guess for the lists: the real time follows from the questions
    level = level_for(scores_of(db, data.topic, [user.id]).get(user.id, 0))
    return save_challenge(
        db,
        user.id,
        topic_name(data.topic),
        usual_seconds(data.topic, level) * data.question_count,
        [],
        field=data.topic,
        source="bank",
        planned_count=data.question_count,
    )


@router.get("/own-topic")
def own_topic(user: User = Depends(get_current_user)) -> dict[str, bool]:
    """Whether people can choose their own topic, which the AI writes. The website hides that choice when they can't."""
    return {"open": is_ready()}


@router.post("/generate", response_model=ChallengeSummary, status_code=status.HTTP_201_CREATED)
def generate_challenge(
    data: ChallengeGenerate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Have the AI write a challenge about your own topic. You must be logged in.
    The answers are saved on the server and are not sent back. It's just for fun: points only come from our bank."""
    check_daily_limit(db, user)
    owner_id = user.id
    # Our own questions decide someone's points, so their best topic says how hard this should be
    level = level_for(max(scores_of(db, topic, [user.id]).get(user.id, 0) for topic in TOPICS))
    difficulty = difficulty_for(level)
    # Let go of the database while we wait for the AI, which can take a while
    db.rollback()

    try:
        title, questions = generate_quiz(data.topic, data.question_count, difficulty)
    except AIError as error:
        raise HTTPException(status_code=error.status_code, detail=error.message) from None

    rows = [
        Question(
            position=position,
            text=question.text,
            options=question.options,
            correct_index=question.correct_index,
            seconds=seconds_to_choose(difficulty, question.text, question.options),
        )
        for position, question in enumerate(questions)
    ]
    return save_challenge(db, owner_id, title, sum(row.seconds for row in rows), rows, source="topic")


@router.get("/mine", response_model=list[ChallengeSummary])
def my_challenges(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List the challenges you created, newest first."""
    return db.scalars(
        select(Challenge)
        .where(Challenge.owner_id == user.id)
        .options(
            selectinload(Challenge.questions),
            # Needed to tell whether a challenge is waiting, live or finished
            selectinload(Challenge.participants).selectinload(Participant.answers),
        )
        .order_by(Challenge.created_at.desc())
        .limit(100)
    ).all()


@router.get("/joined", response_model=list[ChallengeSummary])
def joined_challenges(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Challenges other people invited you to and you accepted, newest first."""
    return db.scalars(
        select(Challenge)
        .join(Participant, Participant.challenge_id == Challenge.id)
        .where(Participant.user_id == user.id, Challenge.owner_id != user.id)
        .options(
            selectinload(Challenge.questions),
            # Needed to tell whether a challenge is waiting, live or finished
            selectinload(Challenge.participants).selectinload(Participant.answers),
        )
        .order_by(Challenge.created_at.desc())
        .limit(50)
    ).all()
