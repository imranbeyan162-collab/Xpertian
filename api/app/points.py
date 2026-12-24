# api/app/points.py
"""Points: each place in a challenge wins or loses points, counted separately in every topic.

The rule (the website shows the same one, and shared/points-table.json has examples):
- How much a win is worth depends on your own points: at the start you climb fast and lose nothing,
  and from 2,000 on, what you win comes from the people you beat.
- Against one person you win or lose that amount once. In a bigger group it's shared out by place:
  first of ten wins it 5 times, last of ten loses it 5 times, and the middle gets about nothing.
- Players who tie share the points of their places. Nobody goes below 0.
- In a new topic you start at half of your best topic, so strong players don't begin among beginners.
- Only so many challenges a day count, so friends can't lose to each other on purpose all day.
"""

import uuid
from datetime import datetime, timedelta, timezone
from fractions import Fraction
from itertools import combinations

from fastapi import APIRouter, Depends
from sqlalchemy import and_, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session, selectinload

from app.auth import get_current_user
from app.bank import learn, level_for
from app.clock import clock, finished_at
from app.database import get_db
from app.fields import OPEN_FIELDS, TOPICS, field_name, topic_name
from app.models import Challenge, FieldScore, Participant, PointsEntry, User
from app.schemas import FieldOut, MyPointsOut, MyTopicPoints

MIN_PLAYERS = 2
MAX_PLAYERS = 10
# What a win and a loss are worth against one other person: (below this many points, win, loss)
AMOUNTS = ((1000, 100, 0), (2000, 50, 25), (None, 25, 25))
# Points only count when nobody is further apart than this
MOST_APART = 400
# The same two people can play this many point challenges together in a day
DAILY_PAIR_LIMIT = 3
# From this many points on, only this many point challenges a day count, no matter against whom
STRONG = 2000
DAILY_LIMIT = 5
# Nobody starts a new topic above this
MOST_AT_START = 1000

OWN_TOPIC = "Just for fun: points only come from Xpertia's own questions."
NO_TOPIC = "Just for fun: this topic doesn't give points."
MIXED = "Just for fun: points need everyone here to have {field} as their field."
TOO_FEW = "Points count once at least 2 people play."
TOO_MANY = "Just for fun: points count for 2 to 10 players."
TOO_FAR = f"Just for fun: your points are more than {MOST_APART} apart."
TOO_OFTEN = "Just for fun: some of you have already played 3 point challenges together today."
ENOUGH_TODAY = f"Just for fun: someone here has already played their {DAILY_LIMIT} point challenges for today."

router = APIRouter(prefix="/points", tags=["points"])


# ---------- The rule, with no database ----------


def shares_by_place(players: int) -> list[Fraction]:
    """How many times the amount each place wins or loses, first to last.
    2 players: 1, -1. 5 players: 2.5, 1.5, 0, -1.5, -2.5. 10 players: 5 ... 1, -1 ... -5."""
    count = max(MIN_PLAYERS, min(MAX_PLAYERS, players))
    winners = count // 2
    top = Fraction(count, 2)
    shares = []
    for place in range(1, count + 1):
        from_bottom = count + 1 - place
        if place <= winners:
            shares.append(top - (place - 1))
        elif from_bottom <= winners:
            shares.append(-(top - (from_bottom - 1)))
        else:
            shares.append(Fraction(0))
    return shares


def worth(share: Fraction, points: int) -> int:
    """What this share is worth to someone with this many points."""
    win, loss = next((win, loss) for up_to, win, loss in AMOUNTS if up_to is None or points < up_to)
    size = abs(share) * (win if share > 0 else loss)
    rounded = int(size + Fraction(1, 2))
    return rounded if share > 0 else -rounded


def points_by_place(players: int, points: int) -> list[int]:
    """What each place is worth to someone with this many points, first to last."""
    return [worth(share, points) for share in shares_by_place(players)]


def shared_places(tie_keys: list) -> list[Fraction]:
    """The shares for players in their final order. Neighbours with the same tie key
    finished level, so they split the places they cover."""
    table = shares_by_place(len(tie_keys))
    result = [Fraction(0)] * len(tie_keys)
    start = 0
    while start < len(tie_keys):
        end = start
        while end + 1 < len(tie_keys) and tie_keys[end + 1] == tie_keys[start]:
            end += 1
        share = sum(table[start : end + 1]) / (end - start + 1)
        for index in range(start, end + 1):
            result[index] = share
        start = end + 1
    return result


def starting_points(best: int) -> int:
    """Where someone starts in a new topic, from the points in their best one."""
    return min(MOST_AT_START, best // 2)


def points_in(topic: str, played: dict[str, int]) -> tuple[int, str]:
    """Someone's points in a topic. If they never played it for points, that's where they would start,
    together with the topic it comes from. played has their points in every topic they did play."""
    if topic in played:
        return played[topic], ""
    related = [key for key in played if key in TOPICS and TOPICS[key].field == TOPICS[topic].field]
    best = max(related, key=lambda key: played[key], default="")
    start = starting_points(played[best]) if best else 0
    return start, best if start else ""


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


def used_today(entries: list[tuple], player) -> int:
    """How many of today's point challenges count towards someone's daily limit: the ones they played with
    STRONG points or more. entries are (challenge_id, user_id, points before) from the last day, and the
    points are None while a challenge is still running."""
    return sum(1 for _, user_id, before in entries if user_id == player and (before is None or before >= STRONG))


def decide(
    source: str, topic: str, player_fields: list[str], scores: list[int], pair_count: int, strong_count: int = 0
) -> tuple[bool, str]:
    """Whether a challenge gives points, and if not, why.
    player_fields are the players' own fields, and scores their points in the challenge's topic.
    pair_count is the most that two of them played together today, and strong_count the most that someone
    with STRONG points or more has used up of their daily limit."""
    if source != "bank":
        return False, OWN_TOPIC
    if topic not in TOPICS:
        return False, NO_TOPIC
    if len(player_fields) < MIN_PLAYERS:
        return False, TOO_FEW
    if len(player_fields) > MAX_PLAYERS:
        return False, TOO_MANY
    if any(player_field != TOPICS[topic].field for player_field in player_fields):
        return False, MIXED.format(field=field_name(TOPICS[topic].field))
    if max(scores) - min(scores) > MOST_APART:
        return False, TOO_FAR
    if pair_count >= DAILY_PAIR_LIMIT:
        return False, TOO_OFTEN
    if strong_count >= DAILY_LIMIT:
        return False, ENOUGH_TODAY
    return True, ""


# ---------- With the database ----------


def scores_of(db: Session, topic: str, user_ids: list) -> dict:
    """Each person's points in a topic. For people who never played it, that's where they would start."""
    if not user_ids or topic not in TOPICS:
        return {}
    played: dict = {user_id: {} for user_id in user_ids}
    for user_id, key, points in db.execute(
        select(FieldScore.user_id, FieldScore.field, FieldScore.points).where(
            FieldScore.user_id.in_(user_ids), FieldScore.played > 0
        )
    ):
        played[user_id][key] = points
    return {user_id: points_in(topic, theirs)[0] for user_id, theirs in played.items()}


def started_today(db: Session, user_ids: list) -> list[tuple]:
    """The point challenges these people started in the last day: (challenge_id, user_id, points before).
    The ones that are still running are here too, so starting many at once doesn't get around a limit."""
    one_day_ago = datetime.now(timezone.utc) - timedelta(days=1)
    rows = db.execute(
        select(Participant.challenge_id, Participant.user_id, PointsEntry.total - PointsEntry.change)
        .join(Challenge, Challenge.id == Participant.challenge_id)
        .outerjoin(
            PointsEntry,
            and_(
                PointsEntry.challenge_id == Participant.challenge_id,
                PointsEntry.user_id == Participant.user_id,
            ),
        )
        .where(
            Participant.user_id.in_(user_ids),
            Challenge.gives_points.is_(True),
            Challenge.started_at >= one_day_ago,
        )
    )
    return [tuple(row) for row in rows]


def check_points(db: Session, challenge: Challenge) -> tuple[bool, str]:
    """Whether this challenge would give points if it started now."""
    user_ids = [participant.user_id for participant in challenge.participants]
    player_fields = [participant.user.field for participant in challenge.participants]
    # Check everything that needs no database first
    quick = decide(challenge.source, challenge.field, player_fields, [0] * len(user_ids), 0)
    if not quick[0]:
        return quick
    scores = scores_of(db, challenge.field, user_ids)
    entries = started_today(db, user_ids)
    return decide(
        challenge.source,
        challenge.field,
        player_fields,
        [scores.get(user_id, 0) for user_id in user_ids],
        busiest_pair([(challenge_id, user_id) for challenge_id, user_id, _ in entries], user_ids),
        max((used_today(entries, user_id) for user_id in user_ids if scores.get(user_id, 0) >= STRONG), default=0),
    )


def final_order(challenge: Challenge) -> list[tuple[Participant, tuple]]:
    """Players from first to last, each with a key that is equal when two players tied.
    Most right answers wins; on a tie, whoever needed less time."""
    rows = []
    for participant in challenge.participants:
        correct = sum(1 for answer in participant.answers if answer.is_correct)
        rows.append((participant, (correct, finished_at(challenge, participant).timestamp())))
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
        shares = shared_places([key for _, key in order])
        user_ids = sorted(participant.user_id for participant, _ in order)
        starts = scores_of(db, challenge.field, user_ids)
        # Make sure everyone has a row for this topic, then lock the rows in a fixed order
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
        keys = [key for _, key in order]
        winning_key = keys[0]
        for (participant, key), share in zip(order, shares):
            row = rows[participant.user_id]
            if row.played == 0:
                # Their first challenge for points in this topic
                row.points = starts[participant.user_id]
            before = row.points
            row.points = max(0, before + worth(share, before))
            row.played += 1
            if key == winning_key:
                row.won += 1
            db.add(
                PointsEntry(
                    user_id=participant.user_id,
                    challenge_id=challenge.id,
                    field=challenge.field,
                    # Players who tied have the same place: 1st, 1st, 3rd
                    place=keys.index(key) + 1,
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
        # In the order they were played, because what a win is worth depends on the points you had
        .order_by(Challenge.started_at)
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
    """Your points and level in every topic of your field, plus points you kept from other fields.
    Every topic keeps its own points: they're never added together."""
    settle_my_finished(db, user)
    rows = {
        row.field: row
        for row in db.scalars(select(FieldScore).where(FieldScore.user_id == user.id, FieldScore.played > 0))
    }
    played = {key: row.points for key, row in rows.items()}
    strong = any(points >= STRONG for points in played.values())
    left_today = max(0, DAILY_LIMIT - used_today(started_today(db, [user.id]), user.id)) if strong else None

    def in_topic(key: str) -> MyTopicPoints:
        row = rows.get(key)
        points, start_from = points_in(key, played)
        return MyTopicPoints(
            key=key,
            name=topic_name(key),
            points=points,
            level=level_for(points),
            played=row.played if row else 0,
            won=row.won if row else 0,
            start_from=topic_name(start_from),
            left_today=left_today if points >= STRONG else None,
        )

    mine = [key for key, topic in TOPICS.items() if topic.field == user.field]
    others = [in_topic(key) for key in rows if key not in mine and topic_name(key)]
    return MyPointsOut(
        field=user.field,
        topics=[in_topic(key) for key in mine],
        others=sorted(others, key=lambda topic: (-topic.points, topic.name)),
    )
