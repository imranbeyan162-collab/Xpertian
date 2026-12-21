# api/app/points.py
"""Points: each place in a challenge wins or loses points, counted separately in every field.

The rule (the website shows the same one):
- First place wins 5 points for every player: 10 against one person, 50 against nine.
- Each place below wins 10 fewer. The bottom half loses the same amounts, and the middle place
  gets 0 when the number of players is odd.
- Players who tie share the points of their places. Nobody goes below 0.
"""

import uuid
from datetime import datetime, timedelta, timezone
from itertools import combinations

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session, selectinload

from app.auth import get_current_user
from app.bank import learn, level_of_group
from app.clock import clock
from app.database import get_db
from app.fields import FIELDS, OPEN_FIELDS, field_name
from app.models import Challenge, FieldScore, Participant, PointsEntry, User
from app.schemas import FieldOut, MyFieldPoints, MyPointsOut

MIN_PLAYERS = 2
MAX_PLAYERS = 10
# Everyone must be within this many points of the middle of the group
CLOSE_RANGE = 100
# The same two people can play this many point challenges together in a day
DAILY_PAIR_LIMIT = 3

FROM_PHOTO = "Just for fun: it was made from a photo, so whoever made it may know the answers."
OWN_TOPIC = "Just for fun: points only come from Xpertia's own questions."
NO_FIELD = "Just for fun: it isn't in a field that gives points."
TOO_EASY = "Just for fun: these questions are below your level."
MIXED = "Just for fun: points need everyone here to have {field} as their field."
TOO_FEW = "Points count once at least 2 people play."
TOO_MANY = "Just for fun: points count for 2 to 10 players."
TOO_FAR = "Just for fun: the players' points are too far apart."
TOO_OFTEN = "Just for fun: some of you have already played 3 point challenges together today."

router = APIRouter(prefix="/points", tags=["points"])


# ---------- The rule, with no database ----------


def points_by_place(players: int) -> list[int]:
    """Points for each place, first to last.
    2 players: +10 -10. 5 players: +25 +15 0 -15 -25. 10 players: +50 ... +10, -10 ... -50."""
    count = max(MIN_PLAYERS, min(MAX_PLAYERS, players))
    winners = count // 2
    top = 5 * count
    points = []
    for place in range(1, count + 1):
        from_bottom = count + 1 - place
        if place <= winners:
            points.append(top - 10 * (place - 1))
        elif from_bottom <= winners:
            points.append(-(top - 10 * (from_bottom - 1)))
        else:
            points.append(0)
    return points


def shared_points(tie_keys: list) -> list[int]:
    """Points for players in their final order. Neighbours with the same tie key
    finished level, so they share the points of the places they cover."""
    table = points_by_place(len(tie_keys))
    result = [0] * len(tie_keys)
    start = 0
    while start < len(tie_keys):
        end = start
        while end + 1 < len(tie_keys) and tie_keys[end + 1] == tie_keys[start]:
            end += 1
        share = round(sum(table[start : end + 1]) / (end - start + 1))
        for index in range(start, end + 1):
            result[index] = share
        start = end + 1
    return result


def busiest_pair(entries: list[tuple], players: list) -> int:
    """The most point challenges any two of these players have played together.
    entries are (challenge_id, user_id) pairs from the last day."""
    together: dict = {}
    for challenge_id, user_id in entries:
        together.setdefault(challenge_id, set()).add(user_id)
    most = 0
    for first, second in combinations(players, 2):
        shared = sum(1 for members in together.values() if first in members and second in members)
        most = max(most, shared)
    return most


def decide(
    source: str, field: str, player_fields: list[str], scores: list[int], pair_count: int, chosen_level: int = 0
) -> tuple[bool, str]:
    """Whether a challenge gives points, and if not, why.
    player_fields are the players' own fields, and scores their points in the challenge's field.
    chosen_level is the level the host picked, or 0 for the players' own level."""
    if source == "photo":
        return False, FROM_PHOTO
    if source != "bank":
        return False, OWN_TOPIC
    if field not in OPEN_FIELDS:
        return False, NO_FIELD
    if len(player_fields) < MIN_PLAYERS:
        return False, TOO_FEW
    if len(player_fields) > MAX_PLAYERS:
        return False, TOO_MANY
    if any(player_field != field for player_field in player_fields):
        return False, MIXED.format(field=field_name(field))
    if max(scores) - min(scores) > 2 * CLOSE_RANGE:
        return False, TOO_FAR
    if 0 < chosen_level < level_of_group(scores):
        return False, TOO_EASY
    if pair_count >= DAILY_PAIR_LIMIT:
        return False, TOO_OFTEN
    return True, ""


# ---------- With the database ----------


def scores_of(db: Session, field: str, user_ids: list) -> dict:
    """Each person's points in a field. People who never played it have 0."""
    if not user_ids or field not in FIELDS:
        return {}
    rows = db.execute(
        select(FieldScore.user_id, FieldScore.points).where(
            FieldScore.field == field, FieldScore.user_id.in_(user_ids)
        )
    ).all()
    return {user_id: points for user_id, points in rows}


def check_points(db: Session, challenge: Challenge) -> tuple[bool, str]:
    """Whether this challenge would give points if it started now."""
    user_ids = [participant.user_id for participant in challenge.participants]
    player_fields = [participant.user.field for participant in challenge.participants]
    # Check everything that needs no database first
    quick = decide(
        challenge.source, challenge.field, player_fields, [0] * len(user_ids), 0, challenge.level
    )
    if not quick[0]:
        return quick
    scores = scores_of(db, challenge.field, user_ids)
    one_day_ago = datetime.now(timezone.utc) - timedelta(days=1)
    entries = db.execute(
        select(PointsEntry.challenge_id, PointsEntry.user_id).where(
            PointsEntry.user_id.in_(user_ids), PointsEntry.created_at >= one_day_ago
        )
    ).all()
    return decide(
        challenge.source,
        challenge.field,
        player_fields,
        [scores.get(user_id, 0) for user_id in user_ids],
        busiest_pair([(row[0], row[1]) for row in entries], user_ids),
        challenge.level,
    )


def final_order(challenge: Challenge) -> list[tuple[Participant, tuple]]:
    """Players from first to last, each with a key that is equal when two players tied.
    Most right answers wins; on a tie, whoever finished answering first. No answers means last."""
    rows = []
    for participant in challenge.participants:
        correct = sum(1 for answer in participant.answers if answer.is_correct)
        last = max((answer.answered_at for answer in participant.answers), default=None)
        # Sort no-answer players after everyone, using a moment far in the future
        when = last.timestamp() if last is not None else float("inf")
        rows.append((participant, (correct, when)))
    rows.sort(key=lambda row: (-row[1][0], row[1][1], row[0].user.username))
    return rows


def settle(db: Session, challenge_id) -> None:
    """Hand out the points for a finished challenge. Safe to call many times and from many
    requests at once: the challenge row is locked, and points are given only once."""
    challenge = db.scalar(
        select(Challenge)
        .where(Challenge.id == challenge_id)
        .with_for_update()
        .options(
            selectinload(Challenge.questions),
            selectinload(Challenge.participants).selectinload(Participant.user),
            selectinload(Challenge.participants).selectinload(Participant.answers),
        )
        .execution_options(populate_existing=True)
    )
    if challenge is None or challenge.settled_at is not None or clock(challenge)[0] != "finished":
        db.rollback()
        return

    if challenge.gives_points:
        order = final_order(challenge)
        changes = shared_points([key for _, key in order])
        user_ids = sorted(participant.user_id for participant, _ in order)
        # Make sure everyone has a row for this field, then lock the rows in a fixed order
        db.execute(
            insert(FieldScore)
            .values(
                [
                    {"id": uuid.uuid4(), "user_id": user_id, "field": challenge.field, "points": 0, "played": 0, "won": 0}
                    for user_id in user_ids
                ]
            )
            .on_conflict_do_nothing(index_elements=["user_id", "field"])
        )
        rows = {
            row.user_id: row
            for row in db.scalars(
                select(FieldScore)
                .where(FieldScore.field == challenge.field, FieldScore.user_id.in_(user_ids))
                .order_by(FieldScore.user_id)
                .with_for_update()
            )
        }
        winning_key = order[0][1]
        for place, ((participant, key), change) in enumerate(zip(order, changes), start=1):
            row = rows[participant.user_id]
            before = row.points
            row.points = max(0, before + change)
            row.played += 1
            if key == winning_key:
                row.won += 1
            db.add(
                PointsEntry(
                    user_id=participant.user_id,
                    challenge_id=challenge.id,
                    field=challenge.field,
                    place=place,
                    players=len(order),
                    change=row.points - before,
                    total=row.points,
                )
            )

    learn(db, challenge)
    challenge.settled_at = datetime.now(timezone.utc)
    db.commit()


def entries_for(db: Session, challenge_id) -> dict:
    """What a finished challenge did to each player's points, by user id."""
    return {
        entry.user_id: entry
        for entry in db.scalars(select(PointsEntry).where(PointsEntry.challenge_id == challenge_id))
    }


def settle_my_finished(db: Session, user: User) -> None:
    """Hand out points for challenges you played that ended while nobody was looking."""
    waiting = db.scalars(
        select(Challenge)
        .join(Participant, Participant.challenge_id == Challenge.id)
        .where(
            Participant.user_id == user.id,
            Challenge.status == "live",
            Challenge.settled_at.is_(None),
        )
        .options(
            selectinload(Challenge.questions),
            selectinload(Challenge.participants).selectinload(Participant.answers),
        )
        .limit(10)
    ).all()
    finished = [challenge.id for challenge in waiting if clock(challenge)[0] == "finished"]
    db.rollback()
    for challenge_id in finished:
        settle(db, challenge_id)


# ---------- Routes ----------


@router.get("/fields", response_model=list[FieldOut])
def fields():
    """The fields people can play in right now."""
    return [FieldOut(key=key, name=field_name(key)) for key in OPEN_FIELDS]


@router.get("/me", response_model=MyPointsOut)
def my_points(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Your points in your field now, plus the points you kept in other fields you played before.
    Every field keeps its own points: they're never added together."""
    settle_my_finished(db, user)
    rows = {row.field: row for row in db.scalars(select(FieldScore).where(FieldScore.user_id == user.id))}

    def points_in(key: str) -> MyFieldPoints:
        row = rows.get(key)
        return MyFieldPoints(
            key=key,
            name=field_name(key),
            points=row.points if row else 0,
            played=row.played if row else 0,
            won=row.won if row else 0,
        )

    others = [
        points_in(key) for key, row in rows.items() if key != user.field and key in FIELDS and row.played > 0
    ]
    return MyPointsOut(
        field=user.field,
        current=points_in(user.field) if user.field in FIELDS else None,
        others=sorted(others, key=lambda field: (-field.points, field.name)),
    )
