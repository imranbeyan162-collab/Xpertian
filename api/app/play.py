# api/app/play.py
import math
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.auth import get_current_user
from app.bank import level_of_group, pick_questions, questions_from, remember, usual_seconds
from app.clock import clock, finished_at, opens_in, progress, seconds_to_choose, time_left, turn_of
from app.database import get_db
from app.fields import topic_name
from app.invitations import find_invitation, invitable_for, send_invitation
from app.models import Answer, BankItem, Challenge, Participant, Question, QuestionReport, User
from app.numbers import read_number
from app.people import find_user
from app.points import check_points, entries_for, points_by_place, scores_of, settle
from app.schemas import (
    AnswerIn,
    GameOut,
    GameQuestion,
    InviteRequest,
    JoinRequest,
    LobbyOut,
    PlayerOut,
    RankRow,
    ReportIn,
    VoicePass,
)
from app.voice import make_voice_pass

router = APIRouter(prefix="/play", tags=["play"])

MAX_PLAYERS = 100
POINTS_PER_CORRECT = 100
# A written question is taken out of the bank once this many players report it
REPORTS_TO_RETIRE = 2
DAILY_REPORTS = 30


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


def is_pass(answer: Answer) -> bool:
    """Whether they passed on the question or ran out of time, instead of answering."""
    return answer.chosen_index is None and not answer.typed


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


def level_of(challenge: Challenge, db: Session) -> int:
    """The level of the questions. Until the start it follows the points of the people in the room,
    and then it's fixed. Nobody can choose it."""
    if challenge.source != "bank" or challenge.status != "draft":
        return challenge.level
    scores = scores_of(db, challenge.field, [participant.user_id for participant in challenge.participants])
    return level_of_group([scores.get(participant.user_id, 0) for participant in challenge.participants])


def describe(challenge: Challenge, user: User, db: Session) -> LobbyOut:
    """Build the room view of a challenge for one person."""
    current_status, seconds_left = clock(challenge)
    is_host = challenge.owner_id == user.id
    if current_status == "draft":
        # Not decided yet: say what would happen if it started now
        points_on, points_note = check_points(db, challenge)
    else:
        points_on, points_note = bool(challenge.gives_points), challenge.points_note
    level = level_of(challenge, db)
    my_points = scores_of(db, challenge.field, [user.id]).get(user.id, 0) if points_on else 0
    now = datetime.now(timezone.utc)
    count = challenge.question_count
    if challenge.source == "bank" and current_status == "draft":
        # The questions aren't picked yet, so this follows the level of whoever is in the room
        most_seconds = usual_seconds(challenge.field, level) * count
    else:
        most_seconds = challenge.duration_seconds
    return LobbyOut(
        title=challenge.title,
        join_code=challenge.join_code,
        status=current_status,
        duration_seconds=most_seconds,
        seconds_each=round(most_seconds / max(1, count) / 5) * 5,
        question_count=count,
        host=challenge.owner.username,
        host_name=challenge.owner.display_name,
        is_host=is_host,
        you=user.username,
        players=[
            PlayerOut(
                username=participant.user.username,
                display_name=participant.user.display_name,
                avatar_url=participant.user.avatar_url,
                answered=progress(challenge, participant, now),
            )
            for participant in challenge.participants
        ],
        seconds_left=seconds_left,
        # Only the host needs the invite list, and only before the start
        invitable=invitable_for(db, challenge) if is_host and current_status == "draft" else [],
        topic_name=topic_name(challenge.field),
        points_on=points_on,
        points_note=points_note,
        points_by_place=points_by_place(len(challenge.participants), my_points) if points_on else [],
        level=level,
    )


def build_ranking(challenge: Challenge, changes: dict | None = None) -> list[RankRow]:
    """Most correct answers wins. On a tie, whoever needed less time wins.
    changes says how each player's points moved, by user id, when the challenge gave points."""
    rows = []
    for participant in challenge.participants:
        correct = sum(1 for answer in participant.answers if answer.is_correct)
        rows.append((correct, finished_at(challenge, participant), participant))
    rows.sort(key=lambda row: (-row[0], row[1], row[2].user.username))

    return [
        RankRow(
            username=participant.user.username,
            display_name=participant.user.display_name,
            avatar_url=participant.user.avatar_url,
            score=correct * POINTS_PER_CORRECT,
            correct=correct,
            answered=sum(1 for answer in participant.answers if not is_pass(answer)),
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
    """Open the first question for everyone. Only the host can do this, and only once."""
    challenge = find_challenge(code, db)
    if challenge.owner_id != user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Only the host can start the challenge."
        )
    # Hold on to the row, so pressing Start twice at once can't pick two sets of questions
    waiting = db.scalar(select(Challenge.status).where(Challenge.id == challenge.id).with_for_update())
    if waiting != "draft":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="This challenge has already started."
        )

    # One start at a time for these players, so two at the same moment can't both be the last one today that counts
    players = sorted(participant.user_id for participant in challenge.participants)
    db.execute(select(User.id).where(User.id.in_(players)).order_by(User.id).with_for_update(key_share=True))
    # Decide now, for good, whether this challenge gives points
    challenge.gives_points, challenge.points_note = check_points(db, challenge)
    if challenge.source == "bank":
        challenge.level = level_of(challenge, db)
        picked = pick_questions(db, challenge.field, players, challenge.level, challenge.planned_count)
        if len(picked) < challenge.planned_count:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Couldn't find new questions. Try again."
            )
        challenge.questions = questions_from(picked)
        remember(db, players, [question.text for question in picked])
    for question in challenge.questions:
        # Challenges made before every question had its own clock
        question.seconds = question.seconds or seconds_to_choose("medium", question.text, question.options)
    challenge.duration_seconds = sum(question.seconds for question in challenge.questions)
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


def as_seen(question: Question, answer: Answer | None = None, finished: bool = False, reported: bool = False) -> GameQuestion:
    """A question for one player. What's right is only included once the challenge is finished."""
    return GameQuestion(
        id=question.id,
        text=question.text,
        drawing=question.drawing,
        options=question.options,
        your_answer=answer.chosen_index if answer else None,
        your_typed=(answer.typed or None) if answer else None,
        correct_index=question.correct_index if finished else None,
        correct_answer=(question.answer or None) if finished else None,
        got_it=bool(answer and answer.is_correct) if finished else None,
        reported=reported,
    )


def running_game(challenge: Challenge, participant: Participant) -> GameOut:
    """The one question in front of this player, and nothing about the ones that come later."""
    current_status, seconds_left = clock(challenge)
    reply = GameOut(status=current_status, question_count=len(challenge.questions), seconds_left=seconds_left or 0)
    if current_status != "live":
        return reply
    now = datetime.now(timezone.utc)
    turn = turn_of(challenge, participant, now)
    if turn.index < len(challenge.questions):
        question = challenge.questions[turn.index]
        reply.number = turn.index + 1
        pause = opens_in(turn, now)
        if pause > 0:
            # Not a word about the question before it opens
            reply.opens_in = math.ceil(pause * 100) / 100
            return reply
        reply.current = as_seen(question)
        reply.question_seconds = question.seconds
        reply.question_seconds_left = round(time_left(challenge, turn, now), 2)
    return reply


@router.get("/{code}/game", response_model=GameOut)
def game(
    code: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """The game for one player: the question in front of them while it runs, and afterwards all the
    questions with their answers and the ranking."""
    challenge = find_challenge(code, db)
    participant = require_player(challenge, user)

    current_status, _ = clock(challenge)
    if current_status == "draft":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="The challenge hasn't started yet."
        )
    if current_status == "live":
        return running_game(challenge, participant)

    # Hand out the points (only the first request really does it), then read what happened
    if challenge.settled_at is None:
        settle(db, challenge.id)
        challenge = find_challenge(code, db)
        participant = require_player(challenge, user)
    entries = entries_for(db, challenge.id)
    mine = entries.get(user.id)
    my_answers = {answer.question_id: answer for answer in participant.answers}
    reported = set(
        db.scalars(
            select(QuestionReport.question_id).where(
                QuestionReport.user_id == user.id,
                QuestionReport.question_id.in_([question.id for question in challenge.questions]),
            )
        )
    )
    return GameOut(
        status="finished",
        question_count=len(challenge.questions),
        questions=[
            as_seen(question, my_answers.get(question.id), finished=True, reported=question.id in reported)
            for question in challenge.questions
        ],
        ranking=build_ranking(challenge, {key: entry.change for key, entry in entries.items()}),
        topic_name=topic_name(challenge.field),
        points_on=bool(challenge.gives_points),
        points_note=challenge.points_note,
        your_total=mine.total if mine is not None else None,
    )


@router.post("/{code}/answer", response_model=GameOut)
def answer(
    code: str,
    data: AnswerIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Lock in the answer to the question in front of you, or pass, and get the next question. It is marked
    here on the server, and the reply never says whether it was right, so nobody can use it to cheat."""
    challenge = find_challenge(code, db)
    participant = require_player(challenge, user)

    current_status, _ = clock(challenge)
    if current_status == "draft":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="The challenge hasn't started yet."
        )
    if current_status == "finished":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Time's up.")
    if all(question.id != data.question_id for question in challenge.questions):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="That question isn't part of this challenge.",
        )

    now = datetime.now(timezone.utc)
    turn = turn_of(challenge, participant, now)
    question = challenge.questions[turn.index] if turn.index < len(challenge.questions) else None
    if question is None or question.id != data.question_id or opens_in(turn, now) > 0:
        # Too late, answered already, or not open yet
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="That question isn't open.")

    chosen, typed, right = None, "", False
    if data.passed:
        pass
    elif question.options:
        if data.chosen_index is None or data.chosen_index >= len(question.options):
            raise HTTPException(status_code=422, detail="Pick one of the options.")
        chosen = data.chosen_index
        right = chosen == question.correct_index
    else:
        typed = (data.typed or "").strip()
        number = read_number(typed)
        if number is None:
            raise HTTPException(status_code=422, detail="Type a number, like 12, 3/4 or 0.5.")
        right = number == read_number(question.answer)

    participant.answers.append(
        # Our own clock, the same one that decides when a question closes
        Answer(question_id=question.id, chosen_index=chosen, typed=typed, is_correct=right, answered_at=now)
    )
    reply = running_game(challenge, participant)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="That question isn't open.") from None
    return reply


@router.post("/{code}/report")
def report(
    code: str,
    data: ReportIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Say something is wrong with a question, once the challenge is over. A written question leaves the bank when
    enough different players report it. Recipes stay: their reports are for us to read."""
    challenge = find_challenge(code, db)
    require_player(challenge, user)
    if clock(challenge)[0] != "finished":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="You can report a question once the challenge is over."
        )
    question = next((q for q in challenge.questions if q.id == data.question_id), None)
    if question is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="That question isn't part of this challenge."
        )
    one_day_ago = datetime.now(timezone.utc) - timedelta(days=1)
    sent_today = db.scalar(
        select(func.count())
        .select_from(QuestionReport)
        .where(QuestionReport.user_id == user.id, QuestionReport.created_at >= one_day_ago)
    )
    if sent_today >= DAILY_REPORTS:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="That's enough reports for today. Thank you!"
        )

    db.add(
        QuestionReport(user_id=user.id, question_id=question.id, bank_key=question.bank_key, reason=data.reason)
    )
    try:
        db.flush()
    except IntegrityError:
        # They already reported it, so there's nothing more to do
        db.rollback()
        return {"saved": True}
    # Count people, not reports: one person who saw it in two games is still one person
    people = db.scalar(
        select(func.count(func.distinct(QuestionReport.user_id))).where(
            QuestionReport.bank_key == question.bank_key, QuestionReport.bank_key != ""
        )
    )
    db.execute(update(BankItem).where(BankItem.key == question.bank_key).values(reports=people))
    db.execute(
        update(BankItem)
        .where(BankItem.key == question.bank_key, BankItem.maker != "code", BankItem.reports >= REPORTS_TO_RETIRE)
        .values(retired=True)
    )
    db.commit()
    return {"saved": True}
