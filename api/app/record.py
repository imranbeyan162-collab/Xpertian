# api/app/record.py
"""A person's record: their points in every topic they play, how many opponents they beat, and how
the two of you stand against each other. Only challenges that gave points count."""

import uuid

from fastapi import APIRouter, Depends
from sqlalchemy import and_, func, select
from sqlalchemy.orm import Session, aliased

from app.auth import get_current_user
from app.bank import level_for
from app.database import get_db
from app.fields import TOPICS, topic_name
from app.models import Challenge, FieldScore, PointsEntry, User
from app.people import find_user
from app.points import settle_my_finished
from app.schemas import Finish, RecordOut, TopicRecord, Versus

# How many of the latest places a topic shows
LATEST = 5

router = APIRouter(prefix="/people", tags=["people"])


def opponents_by_topic(db: Session, user_id: uuid.UUID) -> dict[str, tuple[int, int]]:
    """In every topic: how many opponents this person beat, and how many they met.
    Second of five beat 3 of 4. A tie is no win."""
    mine, theirs = aliased(PointsEntry), aliased(PointsEntry)
    rows = db.execute(
        select(mine.field, func.count().filter(theirs.place > mine.place), func.count())
        .select_from(mine)
        .join(theirs, and_(theirs.challenge_id == mine.challenge_id, theirs.user_id != mine.user_id))
        .where(mine.user_id == user_id)
        .group_by(mine.field)
    )
    return {topic: (beaten, met) for topic, beaten, met in rows}


def latest_by_topic(db: Session, user_id: uuid.UUID) -> dict[str, list[Finish]]:
    """In every topic: the places in the latest challenges, newest first."""
    # By when it was played. The points may have been handed out later.
    newest = func.row_number().over(partition_by=PointsEntry.field, order_by=Challenge.started_at.desc())
    numbered = (
        select(PointsEntry.field, PointsEntry.place, PointsEntry.players, newest.label("number"))
        .join(Challenge, Challenge.id == PointsEntry.challenge_id)
        .where(PointsEntry.user_id == user_id)
        .subquery()
    )
    latest: dict[str, list[Finish]] = {}
    for row in db.execute(select(numbered).where(numbered.c.number <= LATEST).order_by(numbered.c.number)):
        latest.setdefault(row.field, []).append(Finish(place=row.place, players=row.players))
    return latest


def between(db: Session, me_id: uuid.UUID, other_id: uuid.UUID) -> Versus:
    """How often each of us finished ahead of the other, in the challenges we both played."""
    mine, theirs = aliased(PointsEntry), aliased(PointsEntry)
    won, lost, matches = db.execute(
        select(
            func.count().filter(mine.place < theirs.place),
            func.count().filter(mine.place > theirs.place),
            func.count(),
        )
        .select_from(mine)
        .join(theirs, theirs.challenge_id == mine.challenge_id)
        .where(mine.user_id == me_id, theirs.user_id == other_id)
    ).one()
    return Versus(matches=matches, won=won, lost=lost)


@router.get("/u/{username}/record", response_model=RecordOut)
def see_record(
    username: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """How well someone plays. Topics they never played for points are left out."""
    me_id = user.id
    person = find_user(db, username)
    person_id = person.id
    settle_my_finished(db, person)

    scores = db.scalars(select(FieldScore).where(FieldScore.user_id == person_id, FieldScore.played > 0)).all()
    opponents = opponents_by_topic(db, person_id)
    latest = latest_by_topic(db, person_id)
    topics = []
    for score in scores:
        if score.field not in TOPICS:
            continue
        beaten, met = opponents.get(score.field, (0, 0))
        topics.append(
            TopicRecord(
                key=score.field,
                name=topic_name(score.field),
                points=score.points,
                level=level_for(score.points),
                beaten=beaten,
                met=met,
                latest=latest.get(score.field, []),
            )
        )
    return RecordOut(
        topics=sorted(topics, key=lambda topic: (-topic.points, topic.name)),
        versus=None if person_id == me_id else between(db, me_id, person_id),
    )
