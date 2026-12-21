# api/app/play.py
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.auth import get_current_user
from app.clock import clock
from app.database import get_db
from app.fields import field_name
from app.invitations import find_invitation, invitable_for, send_invitation
from app.models import Answer, Challenge, Participant, User
from app.people import find_user
from app.points import check_points, entries_for, points_by_place, settle
from app.schemas import (
    AnswerIn,
    GameOut,
    GameQuestion,
    InviteRequest,
    JoinRequest,
    LobbyOut,
    PlayerOut,
    RankRow,
    VoicePass,
)
from app.voice import make_voice_pass

router = APIRouter(prefix="/play", tags=["play"])

MAX_PLAYERS = 100
POINTS_PER_CORRECT = 100
# Used to sort players who never answered after everyone who did
FAR_FUTURE = datetime.max.replace(tzinfo=timezone.utc)


def find_challenge(code: str, db: Session) -> Challenge:
    """Load a challenge and everything about it in a few quick database trips."""
    challenge = db.scalar(
        select(Challenge)
        .where(Challenge.join_code == code.upper())
        .options(
            selectinload(Challenge.owner),
            selectinload(Challenge.questions),
            selectinload(Challenge.participants).selectinload(Participant.user),
            selectinload(Challenge.participants).selectinload(Participant.answers),
        )
    )
    if challenge is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="No challenge has that code."
        )
    return challenge


def find_player(challenge: Challenge, user: User) -> Participant | None:
    for participant in challenge.participants:
        if participant.user_id == user.id:
            return participant
    return None


def require_player(challenge: Challenge, user: User) -> Participant:
    participant = find_player(challenge, user)
    if participant is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Join this challenge first."
        )
    return participant


def describe(challenge: Challenge, user: User, db: Session) -> LobbyOut:
    """Build the room view of a challenge for one person."""
    current_status, seconds_left = clock(challenge)
    is_host = challenge.owner_id == user.id
    if current_status == "draft":
        # Not decided yet: say what would happen if it started now
        points_on, points_note = check_points(db, challenge)
    else:
        points_on, points_note = bool(challenge.gives_points), challenge.points_note
    return LobbyOut(
        title=challenge.title,
        join_code=challenge.join_code,
        status=current_status,
        duration_seconds=challenge.duration_seconds,
        question_count=len(challenge.questions),
        host=challenge.owner.username,
        host_name=challenge.owner.display_name,
        is_host=is_host,
        you=user.username,
        players=[
            PlayerOut(
                username=participant.user.username,
                display_name=participant.user.display_name,
                avatar_url=participant.user.avatar_url,
                answered=len(participant.answers),
            )
            for participant in challenge.participants
        ],
        seconds_left=seconds_left,
        # Only the host needs the invite list, and only before the start
        invitable=invitable_for(db, challenge) if is_host and current_status == "draft" else [],
        field_name=field_name(challenge.field),
        points_on=points_on,
        points_note=points_note,
        points_by_place=points_by_place(len(challenge.participants)) if points_on else [],
    )


def build_ranking(challenge: Challenge, changes: dict | None = None) -> list[RankRow]:
    """Most correct answers wins. On a tie, whoever finished answering first wins.
    changes says how each player's points moved, by user id, when the challenge gave points."""
    rows = []
    for participant in challenge.participants:
        correct = sum(1 for answer in participant.answers if answer.is_correct)
        last_answer = max((answer.answered_at for answer in participant.answers), default=FAR_FUTURE)
        rows.append((correct, last_answer, participant))
    rows.sort(key=lambda row: (-row[0], row[1], row[2].user.username))

    return [
        RankRow(
            username=participant.user.username,
            display_name=participant.user.display_name,
            avatar_url=participant.user.avatar_url,
            score=correct * POINTS_PER_CORRECT,
            correct=correct,
            answered=len(participant.answers),
            points_change=changes.get(participant.user_id) if changes else None,
        )
        for correct, _, participant in rows
    ]


@router.post("/join", response_model=LobbyOut)
def join(
    data: JoinRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Enter a room. Only the host and invited people get in, so a leaked
    code is useless. Entering twice is fine."""
    challenge = find_challenge(data.code, db)

    if find_player(challenge, user) is None:
        invitation = None
        if challenge.owner_id != user.id:
            invitation = find_invitation(db, challenge.id, user.id)
            if invitation is None or invitation.status == "declined":
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="You need an invitation to join this challenge.",
                )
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
        if invitation is not None:
            invitation.status = "accepted"
        try:
            db.commit()
        except IntegrityError:
            # They joined from two tabs at the same moment. They're in, so carry on.
            db.rollback()
        challenge = find_challenge(data.code, db)

    return describe(challenge, user, db)


@router.get("/{code}", response_model=LobbyOut)
def lobby(
    code: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """See who is in the room. Only people who joined can look."""
    challenge = find_challenge(code, db)
    require_player(challenge, user)
    if challenge.settled_at is None and clock(challenge)[0] == "finished":
        settle(db, challenge.id)
        challenge = find_challenge(code, db)
    return describe(challenge, user, db)


@router.post("/{code}/invite", response_model=LobbyOut)
def invite(
    code: str,
    data: InviteRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Invite one of your connections. Only the host can do this."""
    challenge = find_challenge(code, db)
    if challenge.owner_id != user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Only the host can invite people."
        )
    send_invitation(db, challenge, user, find_user(db, data.username))
    return describe(find_challenge(code, db), user, db)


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

    # Decide now, for good, whether this challenge gives points
    challenge.gives_points, challenge.points_note = check_points(db, challenge)
    challenge.status = "live"
    challenge.started_at = datetime.now(timezone.utc)
    db.commit()
    return describe(find_challenge(code, db), user, db)


@router.get("/{code}/voice", response_model=VoicePass)
def voice(
    code: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """A pass to talk with the other players. Only people in the room get one.
    Voice works in the waiting room and on the results screen, not while the
    questions are running, so nobody can say the answers out loud in the app."""
    challenge = find_challenge(code, db)
    require_player(challenge, user)

    current_status, _ = clock(challenge)
    if current_status == "live":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Voice is off while the challenge is running.",
        )
    # The waiting room and the results screen are two separate voice rooms
    phase = "lobby" if current_status == "draft" else "results"
    url, token = make_voice_pass(f"challenge-{challenge.id}-{phase}", user)
    return VoicePass(url=url, token=token)


@router.get("/{code}/game", response_model=GameOut)
def game(
    code: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """The questions for one player. The right answers and the ranking
    are only included once the challenge is finished."""
    challenge = find_challenge(code, db)
    participant = require_player(challenge, user)

    current_status, seconds_left = clock(challenge)
    if current_status == "draft":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="The challenge hasn't started yet."
        )
    finished = current_status == "finished"
    entries = {}
    if finished:
        # Hand out the points (only the first request really does it), then read what happened
        if challenge.settled_at is None:
            settle(db, challenge.id)
            challenge = find_challenge(code, db)
            participant = require_player(challenge, user)
        entries = entries_for(db, challenge.id)
    my_answers = {answer.question_id: answer.chosen_index for answer in participant.answers}
    mine = entries.get(user.id)

    return GameOut(
        status=current_status,
        seconds_left=seconds_left or 0,
        questions=[
            GameQuestion(
                id=question.id,
                text=question.text,
                options=question.options,
                your_answer=my_answers.get(question.id),
                correct_index=question.correct_index if finished else None,
            )
            for question in challenge.questions
        ],
        ranking=build_ranking(challenge, {key: entry.change for key, entry in entries.items()}) if finished else [],
        field_name=field_name(challenge.field),
        points_on=bool(challenge.gives_points),
        points_note=challenge.points_note,
        your_total=mine.total if mine is not None else None,
    )


@router.post("/{code}/answer")
def answer(
    code: str,
    data: AnswerIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Lock in one answer. It is marked here on the server, and the reply
    never says whether it was right, so nobody can use it to cheat."""
    challenge = find_challenge(code, db)
    participant = require_player(challenge, user)

    current_status, _ = clock(challenge)
    if current_status == "draft":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="The challenge hasn't started yet."
        )
    if current_status == "finished":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Time's up.")

    question = next((q for q in challenge.questions if q.id == data.question_id), None)
    if question is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="That question isn't part of this challenge.",
        )
    if data.chosen_index >= len(question.options):
        raise HTTPException(
            status_code=422, detail="Pick one of the options."
        )

    db.add(
        Answer(
            participant_id=participant.id,
            question_id=question.id,
            chosen_index=data.chosen_index,
            is_correct=data.chosen_index == question.correct_index,
        )
    )
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="You already answered this question."
        ) from None
    return {"saved": True}
