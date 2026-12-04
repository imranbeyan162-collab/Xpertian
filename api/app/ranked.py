# api/app/ranked.py
"""Ranked play: tracks, groups of up to 20, timed rounds, an AI judge, and moving up and down 10 tiers.

There is no clock running in the background. Every time someone opens a ranked page, the referee
(tick) catches up: it hands in answers whose time ran out, scores answers that are waiting,
closes finished rounds, starts groups that are ready and gets their tasks written."""

import logging
import time
import uuid
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.ai import AIError
from app.auth import get_current_user
from app.database import get_db
from app.models import User
from app.ranked_ai import WrittenTask, judge_answers, write_round_tasks
from app.ranked_models import (
    RankedAnswer,
    RankedConsent,
    RankedMember,
    RankedQueueEntry,
    RankedRound,
    RankedStanding,
    RankedTask,
)
from app.ranked_schemas import (
    ConsentIn,
    DraftSaved,
    FieldOut,
    LanguageOut,
    LastResult,
    RankedMe,
    RankedOptions,
    RoundMemberOut,
    RoundOut,
    RoundTaskOut,
    SubmitIn,
    TierOut,
    TrackIn,
    TrackOut,
)
from app.tiers import (
    CONSENT_VERSION,
    FIELDS,
    GRACE,
    GROUP_SIZE,
    LAB_TIER,
    LANGUAGES,
    MAX_TRACKS,
    MIN_GROUP,
    NATIVE_NAMES,
    TIERS,
    Entry,
    personal_deadline,
    plan_moves,
    points_for,
    ready_to_form,
    seconds_until,
    tier_name,
)

router = APIRouter(prefix="/ranked", tags=["ranked"])
logger = logging.getLogger("app.ranked")

# If a request started asking the AI and never finished (for example the server restarted),
# another request may try again after this long
CLAIM_TIMEOUT = timedelta(minutes=3)
# The referee catches up at most this often, so busy pages don't make it work on every request
TICK_EVERY_SECONDS = 5.0
# Answers scored per catch-up, so no single page waits on the AI for long
SCORES_PER_TICK = 2
ROUNDS_CLOSED_PER_TICK = 3

_last_tick = 0.0


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


# ---------- The referee ----------


def hand_in_expired(db: Session, now: datetime) -> None:
    """People who pressed Start but whose time ran out: their saved answers are handed in for them."""
    started = db.scalars(
        select(RankedMember)
        .join(RankedRound)
        .where(RankedMember.status == "started", RankedRound.status == "open")
        .options(selectinload(RankedMember.round))
    ).all()
    changed = False
    for member in started:
        round_ = member.round
        if member.started_at is None or round_.ends_at is None:
            continue
        deadline = personal_deadline(member.started_at, round_.answer_minutes, round_.ends_at)
        if now > deadline + GRACE:
            member.status = "submitted"
            member.submitted_at = deadline
            changed = True
    if changed:
        db.commit()
    else:
        db.rollback()


def judge_member(db: Session, member_id: uuid.UUID) -> bool:
    """Ask the AI judge to score one person's answers. Returns False if the AI couldn't do it now."""
    member = db.get(RankedMember, member_id)
    if member is None or member.status != "submitted":
        db.rollback()
        return True
    round_ = member.round
    tasks = list(round_.tasks)
    texts_by_task = {answer.task_id: answer.text for answer in member.answers}
    task_ids = [task.id for task in tasks]
    written = [WrittenTask(task.prompt, task.rubric) for task in tasks]
    texts = [texts_by_task.get(task.id, "") for task in tasks]
    field_name = FIELDS[round_.field].name if round_.field in FIELDS else round_.field
    language_name = LANGUAGES.get(round_.language, round_.language)
    # Don't keep the database waiting while the AI thinks
    db.rollback()

    try:
        judgements = judge_answers(field_name, language_name, written, texts)
    except AIError as error:
        # The claim stays, so the next try comes a few minutes later instead of on every page view
        logger.warning("Couldn't score member %s yet: %s", member_id, error.message)
        return False

    member = db.get(RankedMember, member_id)
    if member is None or member.status != "submitted":
        db.rollback()
        return True
    answers = {answer.task_id: answer for answer in member.answers}
    for task_id, text, judgement in zip(task_ids, texts, judgements, strict=True):
        answer = answers.get(task_id)
        if answer is None:
            answer = RankedAnswer(member_id=member.id, task_id=task_id, text=text)
            db.add(answer)
        answer.score = judgement.score
        answer.feedback = judgement.feedback
    member.points = points_for([judgement.score for judgement in judgements])
    member.status = "scored"
    member.claimed_at = None
    db.commit()
    return True


def score_waiting(db: Session, now: datetime) -> None:
    """Score answers that were handed in but not judged yet (for example when the AI was busy)."""
    for _ in range(SCORES_PER_TICK):
        member = db.scalar(
            select(RankedMember)
            .where(
                RankedMember.status == "submitted",
                or_(RankedMember.claimed_at.is_(None), RankedMember.claimed_at < now - CLAIM_TIMEOUT),
            )
            .order_by(RankedMember.submitted_at)
            .limit(1)
            .with_for_update(skip_locked=True)
        )
        if member is None:
            db.rollback()
            return
        member.claimed_at = now
        member_id = member.id
        db.commit()
        if not judge_member(db, member_id):
            return
        close_round_if_done(db, member_id, now)


def requeue(db: Session, user_id: uuid.UUID, field: str, language: str, tier: int) -> None:
    """Put someone back in line for the next round at their new tier."""
    already = db.scalar(
        select(RankedQueueEntry.id).where(
            RankedQueueEntry.user_id == user_id,
            RankedQueueEntry.field == field,
            RankedQueueEntry.language == language,
        )
    )
    if already is None:
        db.add(RankedQueueEntry(user_id=user_id, field=field, language=language, tier=tier))


def close_round(db: Session, round_id: uuid.UUID, now: datetime) -> bool:
    """End a round: place everyone, move them up, keep them or move them down, and line them up again.

    Only happens when the round's time is over or everyone has been scored,
    and never while answers are still waiting for the judge."""
    round_ = db.scalar(
        select(RankedRound)
        .where(RankedRound.id == round_id, RankedRound.status == "open")
        .with_for_update(skip_locked=True)
    )
    if round_ is None:
        db.rollback()
        return False
    members = list(round_.members)
    due = round_.ends_at is not None and now >= round_.ends_at + GRACE
    everyone_scored = len(members) > 0 and all(member.status == "scored" for member in members)
    still_busy = any(member.status in ("started", "submitted") for member in members)
    if not (due or everyone_scored) or still_busy:
        db.rollback()
        return False

    # A stable order for the last ties
    ordered = sorted(members, key=lambda member: str(member.id))
    entries = [
        Entry(
            key=member.id,
            submitted=member.status == "scored",
            points=member.points or 0,
            submitted_at=member.submitted_at,
            order=index,
        )
        for index, member in enumerate(ordered)
    ]
    outcomes = {outcome.key: outcome for outcome in plan_moves(entries, round_.tier)}

    for member in members:
        outcome = outcomes[member.id]
        member.place = outcome.place
        member.move = outcome.move
        member.tier_after = outcome.tier_after
        if member.points is None:
            member.points = 0
        # Practice players have no standing and never join real lines
        if member.is_practice:
            continue
        standing = db.scalar(
            select(RankedStanding)
            .where(
                RankedStanding.user_id == member.user_id,
                RankedStanding.field == round_.field,
                RankedStanding.language == round_.language,
            )
            .with_for_update()
        )
        if standing is not None:
            standing.tier = outcome.tier_after
            standing.best_tier = max(standing.best_tier, outcome.tier_after)
            standing.points_total += member.points
            if member.status == "scored":
                standing.rounds_played += 1
        # People who played go straight back in line. People who didn't play have to join again.
        if member.status == "scored":
            requeue(db, member.user_id, round_.field, round_.language, outcome.tier_after)

    round_.status = "closed"
    round_.closed_at = now
    db.commit()
    return True


def close_round_if_done(db: Session, member_id: uuid.UUID, now: datetime) -> None:
    """After someone is scored: if everyone in their round is done, close it now instead of waiting."""
    round_id = db.scalar(select(RankedMember.round_id).where(RankedMember.id == member_id))
    db.rollback()
    if round_id is not None:
        close_round(db, round_id, now)


def close_due_rounds(db: Session, now: datetime) -> None:
    due_ids = db.scalars(
        select(RankedRound.id)
        .where(RankedRound.status == "open", RankedRound.ends_at <= now - GRACE)
        .order_by(RankedRound.ends_at)
        .limit(ROUNDS_CLOSED_PER_TICK)
    ).all()
    db.rollback()
    for round_id in due_ids:
        close_round(db, round_id, now)


def form_groups(db: Session, now: datetime) -> None:
    """Start a group for every line that is ready: 20 people, or 10+ who have waited a day."""
    lines = db.execute(
        select(
            RankedQueueEntry.field,
            RankedQueueEntry.language,
            RankedQueueEntry.tier,
            func.count(),
            func.min(RankedQueueEntry.joined_at),
        ).group_by(RankedQueueEntry.field, RankedQueueEntry.language, RankedQueueEntry.tier)
    ).all()
    db.rollback()
    for field, language, tier, waiting, oldest in lines:
        if field not in FIELDS or not ready_to_form(waiting, oldest, now):
            continue
        # A long line can fill more than one group
        while start_group(db, field, language, tier, now):
            pass


def start_group(db: Session, field: str, language: str, tier: int, now: datetime) -> bool:
    """Take the people at the front of one line and start a round for them. False if the line isn't ready."""
    entries = db.scalars(
        select(RankedQueueEntry)
        .where(
            RankedQueueEntry.field == field,
            RankedQueueEntry.language == language,
            RankedQueueEntry.tier == tier,
        )
        .order_by(RankedQueueEntry.joined_at, RankedQueueEntry.id)
        .limit(GROUP_SIZE)
        .with_for_update(skip_locked=True)
    ).all()
    if not entries or not ready_to_form(len(entries), entries[0].joined_at, now):
        db.rollback()
        return False
    info = FIELDS[field]
    round_ = RankedRound(
        field=field,
        language=language,
        tier=tier,
        status="preparing",
        group_size=len(entries),
        window_hours=info.window_hours,
        answer_minutes=info.answer_minutes,
    )
    db.add(round_)
    db.flush()
    for entry in entries:
        db.add(RankedMember(round_id=round_.id, user_id=entry.user_id, tier_before=tier))
        db.delete(entry)
    db.commit()
    return True


def open_round(round_: RankedRound, title: str, tasks: list[WrittenTask], now: datetime) -> None:
    """Put the written tasks in the round and start its clock."""
    for position, task in enumerate(tasks):
        round_.tasks.append(RankedTask(position=position, prompt=task.prompt, rubric=task.rubric))
    round_.title = title or f"{FIELDS[round_.field].name}: {tier_name(round_.tier)}"
    round_.status = "open"
    round_.starts_at = now
    round_.ends_at = now + timedelta(hours=round_.window_hours)
    round_.claimed_at = None


def prepare_rounds(db: Session, now: datetime) -> None:
    """Ask the AI to write the tasks for one new round."""
    round_ = db.scalar(
        select(RankedRound)
        .where(
            RankedRound.status == "preparing",
            or_(RankedRound.claimed_at.is_(None), RankedRound.claimed_at < now - CLAIM_TIMEOUT),
        )
        .order_by(RankedRound.created_at)
        .limit(1)
        .with_for_update(skip_locked=True)
    )
    if round_ is None:
        db.rollback()
        return
    round_.claimed_at = now
    round_id = round_.id
    field, language, tier = round_.field, round_.language, round_.tier
    db.commit()

    try:
        title, tasks = write_round_tasks(FIELDS[field].name, LANGUAGES.get(language, language), tier, tier_name(tier))
    except AIError as error:
        # The claim stays, so the next try comes a few minutes later instead of on every page view
        logger.warning("Couldn't write the tasks for round %s yet: %s", round_id, error.message)
        return

    round_ = db.get(RankedRound, round_id)
    if round_ is None or round_.status != "preparing":
        db.rollback()
        return
    open_round(round_, title, tasks, utcnow())
    db.commit()


def tick(db: Session, force: bool = False) -> None:
    """Catch up on everything that should have happened since the last look."""
    global _last_tick
    if not force and time.monotonic() - _last_tick < TICK_EVERY_SECONDS:
        return
    _last_tick = time.monotonic()
    now = utcnow()
    try:
        hand_in_expired(db, now)
        score_waiting(db, now)
        close_due_rounds(db, now)
        form_groups(db, now)
        prepare_rounds(db, now)
    except Exception:
        # The referee must never break the page. The problem is written to the API terminal.
        db.rollback()
        logger.exception("The ranked referee hit a problem")


# ---------- Reading things for the website ----------


def has_consent(db: Session, user: User) -> bool:
    return (
        db.scalar(
            select(RankedConsent.id).where(RankedConsent.user_id == user.id, RankedConsent.version == CONSENT_VERSION)
        )
        is not None
    )


def require_consent(db: Session, user: User) -> None:
    if not has_consent(db, user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Agree to the ranked rules first."
        )


def unfinished_membership(db: Session, user: User, field: str, language: str) -> RankedMember | None:
    return db.scalar(
        select(RankedMember)
        .join(RankedRound)
        .where(
            RankedMember.user_id == user.id,
            RankedRound.field == field,
            RankedRound.language == language,
            RankedRound.status != "closed",
        )
        .options(selectinload(RankedMember.round))
    )


def last_result(db: Session, user: User, field: str, language: str) -> LastResult | None:
    member = db.scalar(
        select(RankedMember)
        .join(RankedRound)
        .where(
            RankedMember.user_id == user.id,
            RankedRound.field == field,
            RankedRound.language == language,
            RankedRound.status == "closed",
        )
        .order_by(RankedRound.closed_at.desc())
        .limit(1)
        .options(selectinload(RankedMember.round))
    )
    if member is None or member.place is None or member.move is None or member.tier_after is None:
        return None
    return LastResult(
        round_id=member.round_id,
        place=member.place,
        group_size=member.round.group_size,
        move=member.move,
        tier_before=member.tier_before,
        tier_after=member.tier_after,
        points=member.points or 0,
    )


def describe_track(db: Session, user: User, standing: RankedStanding, now: datetime) -> TrackOut:
    base = {
        "field": standing.field,
        "language": standing.language,
        "tier": standing.tier,
        "best_tier": standing.best_tier,
        "points": standing.points_total,
        "rounds_played": standing.rounds_played,
        "last_result": last_result(db, user, standing.field, standing.language),
    }
    member = unfinished_membership(db, user, standing.field, standing.language)
    if member is not None:
        round_ = member.round
        if round_.status == "preparing":
            state = "preparing"
        elif member.status in ("submitted", "scored"):
            state = "done"
        else:
            state = "playing"
        return TrackOut(
            **base,
            state=state,
            round_id=round_.id,
            round_title=round_.title or None,
            seconds_left=seconds_until(round_.ends_at, now) if round_.ends_at else None,
        )

    entry = db.scalar(
        select(RankedQueueEntry).where(
            RankedQueueEntry.user_id == user.id,
            RankedQueueEntry.field == standing.field,
            RankedQueueEntry.language == standing.language,
        )
    )
    if entry is not None:
        waiting = db.scalar(
            select(func.count())
            .select_from(RankedQueueEntry)
            .where(
                RankedQueueEntry.field == entry.field,
                RankedQueueEntry.language == entry.language,
                RankedQueueEntry.tier == entry.tier,
            )
        )
        return TrackOut(**base, state="waiting", waiting_count=waiting)
    return TrackOut(**base, state="idle")


def describe_me(db: Session, user: User) -> RankedMe:
    now = utcnow()
    standings = db.scalars(
        select(RankedStanding).where(RankedStanding.user_id == user.id).order_by(RankedStanding.created_at)
    ).all()
    return RankedMe(
        consented=has_consent(db, user),
        tracks=[describe_track(db, user, standing, now) for standing in standings],
        max_tracks=MAX_TRACKS,
    )


def load_round(db: Session, round_id: uuid.UUID, user: User) -> tuple[RankedRound, RankedMember]:
    """A round and your place in it. Only people in the round can see it."""
    round_ = db.scalar(
        select(RankedRound)
        .where(RankedRound.id == round_id)
        .options(
            selectinload(RankedRound.tasks),
            selectinload(RankedRound.members).selectinload(RankedMember.user),
            selectinload(RankedRound.members).selectinload(RankedMember.answers),
        )
    )
    if round_ is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="This round doesn't exist.")
    member = next((member for member in round_.members if member.user_id == user.id), None)
    if member is None:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You're not in this round.")
    return round_, member


def describe_round(round_: RankedRound, you: RankedMember, now: datetime) -> RoundOut:
    closed = round_.status == "closed"
    my_seconds_left = None
    if you.status == "started" and you.started_at is not None and round_.ends_at is not None:
        deadline = personal_deadline(you.started_at, round_.answer_minutes, round_.ends_at)
        my_seconds_left = seconds_until(deadline, now)

    # The tasks stay hidden until you press Start, so nobody can read them before their clock runs
    show_tasks = closed or you.status != "joined"
    answers = {answer.task_id: answer for answer in you.answers}
    scored = you.status == "scored"
    tasks = []
    if show_tasks:
        for task in round_.tasks:
            answer = answers.get(task.id)
            tasks.append(
                RoundTaskOut(
                    id=task.id,
                    position=task.position,
                    prompt=task.prompt,
                    my_answer=answer.text if answer is not None else None,
                    score=answer.score if (answer is not None and scored) else None,
                    feedback=(answer.feedback or None) if (answer is not None and scored) else None,
                )
            )

    members = list(round_.members)
    if closed:
        members.sort(key=lambda member: member.place or 10_000)
    members_out = [
        RoundMemberOut(
            username=member.user.username,
            display_name=member.user.display_name,
            avatar_url=member.user.avatar_url,
            you=member.id == you.id,
            status=member.status,
            place=member.place if closed else None,
            points=member.points if closed else None,
            move=member.move if closed else None,
        )
        for member in members
    ]

    return RoundOut(
        id=round_.id,
        title=round_.title,
        field=round_.field,
        language=round_.language,
        tier=round_.tier,
        tier_name=tier_name(round_.tier),
        status=round_.status,
        group_size=round_.group_size,
        answer_minutes=round_.answer_minutes,
        task_count=len(round_.tasks),
        seconds_left=None if closed or round_.ends_at is None else seconds_until(round_.ends_at, now),
        my_status=you.status,
        my_seconds_left=my_seconds_left,
        my_points=you.points if scored else None,
        submitted_count=sum(1 for member in round_.members if member.status in ("submitted", "scored")),
        tasks=tasks,
        members=members_out,
        my_place=you.place if closed else None,
        my_move=you.move if closed else None,
        tier_after=you.tier_after if closed else None,
    )


def save_texts(db: Session, round_: RankedRound, member: RankedMember, data: SubmitIn) -> None:
    """Store (or update) someone's written answers. Only tasks of this round are accepted."""
    task_ids = {task.id for task in round_.tasks}
    answers = {answer.task_id: answer for answer in member.answers}
    for item in data.answers:
        if item.task_id not in task_ids:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail="That task isn't part of this round."
            )
        answer = answers.get(item.task_id)
        if answer is None:
            answer = RankedAnswer(member_id=member.id, task_id=item.task_id, text=item.text)
            db.add(answer)
            answers[item.task_id] = answer
        else:
            answer.text = item.text
    member.paste_attempts = max(member.paste_attempts or 0, data.paste_attempts)


def require_answering(round_: RankedRound, member: RankedMember, now: datetime) -> None:
    """Writing is allowed after Start, before your time is up, and only once."""
    if round_.status != "open":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="This round is closed.")
    if member.status in ("submitted", "scored"):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="You already sent your answers.")
    if member.status != "started" or member.started_at is None or round_.ends_at is None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Press Start first.")
    deadline = personal_deadline(member.started_at, round_.answer_minutes, round_.ends_at)
    if now > deadline + GRACE:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Your time for this round is up.")


# ---------- Routes ----------


@router.get("/options", response_model=RankedOptions)
def options(user: User = Depends(get_current_user)):
    """The tiers, fields and languages, so the website shows the same lists as the server."""
    return RankedOptions(
        tiers=[TierOut(number=index + 1, name=name, lab=index + 1 >= LAB_TIER) for index, name in enumerate(TIERS)],
        fields=[
            FieldOut(key=key, name=info.name, window_hours=info.window_hours, answer_minutes=info.answer_minutes)
            for key, info in FIELDS.items()
        ],
        languages=[LanguageOut(code=code, name=name, native=NATIVE_NAMES.get(code)) for code, name in LANGUAGES.items()],
        group_size=GROUP_SIZE,
        min_group=MIN_GROUP,
        max_tracks=MAX_TRACKS,
    )


@router.get("/me", response_model=RankedMe)
def my_ranked(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    tick(db)
    return describe_me(db, user)


@router.post("/consent", response_model=RankedMe)
def consent(data: ConsentIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not (data.adult and data.agree):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Tick both boxes to join ranked play."
        )
    if not has_consent(db, user):
        db.add(RankedConsent(user_id=user.id, version=CONSENT_VERSION, is_adult=True))
        try:
            db.commit()
        except IntegrityError:
            # Clicked twice: the first click already saved it
            db.rollback()
    return describe_me(db, user)


@router.post("/join", response_model=RankedMe)
def join(data: TrackIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Get in line for a group in one track. Your first time in a track starts at the first tier."""
    require_consent(db, user)
    standing = db.scalar(
        select(RankedStanding).where(
            RankedStanding.user_id == user.id,
            RankedStanding.field == data.field,
            RankedStanding.language == data.language,
        )
    )
    if standing is None:
        tracks = db.scalar(
            select(func.count()).select_from(RankedStanding).where(RankedStanding.user_id == user.id)
        )
        if tracks >= MAX_TRACKS:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"You can compete in up to {MAX_TRACKS} tracks.",
            )
        standing = RankedStanding(user_id=user.id, field=data.field, language=data.language, tier=1, best_tier=1)
        db.add(standing)
        try:
            db.flush()
        except IntegrityError:
            # Clicked twice: the other click already made this track
            db.rollback()
            standing = db.scalar(
                select(RankedStanding).where(
                    RankedStanding.user_id == user.id,
                    RankedStanding.field == data.field,
                    RankedStanding.language == data.language,
                )
            )
            if standing is None:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT, detail="Something changed. Try again."
                ) from None

    if unfinished_membership(db, user, data.field, data.language) is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="You're already in a round in this track."
        )
    requeue(db, user.id, data.field, data.language, standing.tier)
    try:
        db.commit()
    except IntegrityError:
        # Clicked twice: already in line
        db.rollback()
    tick(db, force=True)
    return describe_me(db, user)


@router.post("/leave", response_model=RankedMe)
def leave(data: TrackIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Step out of the line. A round you are already in keeps going."""
    entry = db.scalar(
        select(RankedQueueEntry).where(
            RankedQueueEntry.user_id == user.id,
            RankedQueueEntry.field == data.field,
            RankedQueueEntry.language == data.language,
        )
    )
    if entry is not None:
        db.delete(entry)
        db.commit()
    return describe_me(db, user)


@router.get("/rounds/{round_id}", response_model=RoundOut)
def round_view(round_id: uuid.UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    tick(db)
    round_, member = load_round(db, round_id, user)
    return describe_round(round_, member, utcnow())


@router.post("/rounds/{round_id}/start", response_model=RoundOut)
def start(round_id: uuid.UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Start your own clock and see the tasks."""
    round_, member = load_round(db, round_id, user)
    now = utcnow()
    if round_.status != "open" or round_.ends_at is None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="This round isn't open.")
    if now >= round_.ends_at:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="This round has ended.")
    if member.status == "joined":
        member.status = "started"
        member.started_at = now
        db.commit()
        round_, member = load_round(db, round_id, user)
    return describe_round(round_, member, utcnow())


@router.put("/rounds/{round_id}/draft", response_model=DraftSaved)
def save_draft(
    round_id: uuid.UUID, data: SubmitIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    """Keep what you've written so far, so nothing is lost if the page closes.
    When your time runs out, these answers are handed in for you."""
    round_, member = load_round(db, round_id, user)
    now = utcnow()
    require_answering(round_, member, now)
    save_texts(db, round_, member, data)
    db.commit()
    return DraftSaved(saved_at=now)


@router.post("/rounds/{round_id}/submit", response_model=RoundOut)
def submit(
    round_id: uuid.UUID, data: SubmitIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    """Hand in your answers. The AI judge scores them straight away when it can."""
    round_, member = load_round(db, round_id, user)
    now = utcnow()
    require_answering(round_, member, now)
    save_texts(db, round_, member, data)
    member.status = "submitted"
    member.submitted_at = now
    # This request judges them now, so the referee doesn't do it at the same time
    member.claimed_at = now
    member_id = member.id
    db.commit()

    if judge_member(db, member_id):
        close_round_if_done(db, member_id, utcnow())
    round_, member = load_round(db, round_id, user)
    return describe_round(round_, member, utcnow())
