# api/app/ranked_practice.py
"""A practice round, to try ranked play on your own computer without 19 other people.

It puts you in a group with 19 practice players who have already answered, so you can play
a whole round right away and see yourself move up, stay or move down.

    python -m app.ranked_practice YOUR_USERNAME medicine en
    python -m app.ranked_practice --remove

Practice players and practice rounds are marked as practice, so they never mix with real data."""

import argparse
import random
import secrets
import sys
from datetime import datetime, timedelta, timezone

from sqlalchemy import delete, select

from app.ai import AIError
from app.database import SessionLocal
from app.models import User
from app.ranked import has_consent, open_round, unfinished_membership
from app.ranked_ai import write_round_tasks
from app.ranked_models import RankedAnswer, RankedMember, RankedQueueEntry, RankedRound, RankedStanding
from app.security import hash_password
from app.tiers import FIELDS, GROUP_SIZE, LANGUAGES, MAX_TRACKS, POINTS_PER_SCORE, tier_name

PRACTICE_NAMES = [
    "Maya Chen",
    "Leo Martins",
    "Amara Okafor",
    "Sofia Rossi",
    "Kenji Sato",
    "Lina Haddad",
    "Omar Farouk",
    "Priya Nair",
    "Diego Ramos",
    "Hana Kim",
    "Yusuf Demir",
    "Elena Petrova",
    "Kwame Mensah",
    "Aisha Bello",
    "Mateo Silva",
    "Nora Lind",
    "Ravi Shah",
    "Zara Ali",
    "Tomas Novak",
]
# ".invalid" addresses can never receive email, so these accounts can't be used by anyone
PRACTICE_DOMAIN = "practice.invalid"


def practice_players(db) -> list[User]:
    """The 19 practice players. Made once, then reused."""
    players = []
    for number, name in enumerate(PRACTICE_NAMES[: GROUP_SIZE - 1], start=1):
        username = f"practice_{number:02d}"
        player = db.scalar(select(User).where(User.username == username))
        if player is None:
            player = User(
                email=f"{username}@{PRACTICE_DOMAIN}",
                username=username,
                # A random password nobody knows: nobody can log in as a practice player
                password_hash=hash_password(secrets.token_urlsafe(24)),
                display_name=name,
            )
            db.add(player)
        players.append(player)
    db.flush()
    return players


def make_round(username: str, field: str, language: str) -> int:
    db = SessionLocal()
    try:
        user = db.scalar(select(User).where(User.username == username))
        if user is None:
            print(f"No account is called {username}. Use the username you log in with.")
            return 1
        if not has_consent(db, user):
            print("Open Ranked in the app and agree to the rules first, then run this again.")
            return 1
        if unfinished_membership(db, user, field, language) is not None:
            print("You're already in a round in this track. Finish it, or run: python -m app.ranked_practice --remove")
            return 1

        standing = db.scalar(
            select(RankedStanding).where(
                RankedStanding.user_id == user.id,
                RankedStanding.field == field,
                RankedStanding.language == language,
            )
        )
        if standing is None:
            tracks = len(db.scalars(select(RankedStanding.id).where(RankedStanding.user_id == user.id)).all())
            if tracks >= MAX_TRACKS:
                print(f"You already compete in {MAX_TRACKS} tracks. Practice in one of them instead.")
                return 1
            standing = RankedStanding(user_id=user.id, field=field, language=language, tier=1, best_tier=1)
            db.add(standing)
            db.flush()
        tier = standing.tier

        # You leave the real line for this track while you practice
        db.execute(
            delete(RankedQueueEntry).where(
                RankedQueueEntry.user_id == user.id,
                RankedQueueEntry.field == field,
                RankedQueueEntry.language == language,
            )
        )
        players = practice_players(db)

        print("Asking the AI to write the tasks. This takes a few seconds...")
        try:
            title, tasks = write_round_tasks(FIELDS[field].name, LANGUAGES[language], tier, tier_name(tier))
        except AIError as error:
            print(error.message)
            return 1

        info = FIELDS[field]
        now = datetime.now(timezone.utc)
        round_ = RankedRound(
            field=field,
            language=language,
            tier=tier,
            status="preparing",
            group_size=len(players) + 1,
            window_hours=info.window_hours,
            answer_minutes=info.answer_minutes,
            is_practice=True,
        )
        db.add(round_)
        open_round(round_, title, tasks, now)
        db.flush()

        db.add(RankedMember(round_id=round_.id, user_id=user.id, tier_before=tier))
        for player in players:
            scores = [random.randint(1, 9) for _ in round_.tasks]
            member = RankedMember(
                round_id=round_.id,
                user_id=player.id,
                tier_before=tier,
                status="scored",
                started_at=now - timedelta(minutes=50),
                submitted_at=now - timedelta(minutes=random.randint(5, 45)),
                points=sum(scores) * POINTS_PER_SCORE,
                is_practice=True,
            )
            db.add(member)
            db.flush()
            for task, score in zip(round_.tasks, scores, strict=True):
                db.add(RankedAnswer(member_id=member.id, task_id=task.id, text="Practice answer.", score=score))
        db.commit()

        print(f'Practice round ready: "{round_.title}".')
        print(f"Open Ranked in the app. It's under {info.name} in {LANGUAGES[language]}.")
        return 0
    finally:
        db.close()


def remove() -> int:
    db = SessionLocal()
    try:
        rounds = db.execute(
            delete(RankedRound).where(RankedRound.is_practice.is_(True)).execution_options(synchronize_session=False)
        )
        players = db.execute(
            delete(User).where(User.email.like(f"%@{PRACTICE_DOMAIN}")).execution_options(synchronize_session=False)
        )
        db.commit()
        print(f"Removed {rounds.rowcount} practice rounds and {players.rowcount} practice players.")
        return 0
    finally:
        db.close()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m app.ranked_practice",
        description="Play a practice ranked round with 19 practice players.",
    )
    parser.add_argument("username", nargs="?", help="the username you log in with")
    parser.add_argument("field", nargs="?", choices=list(FIELDS), help="the field")
    parser.add_argument("language", nargs="?", choices=list(LANGUAGES), help="the language code")
    parser.add_argument("--remove", action="store_true", help="delete all practice players and practice rounds")
    args = parser.parse_args(argv)

    if args.remove:
        return remove()
    if not (args.username and args.field and args.language):
        parser.print_usage()
        print("Example: python -m app.ranked_practice YOUR_USERNAME medicine en")
        return 2
    return make_round(args.username.lower(), args.field, args.language)


if __name__ == "__main__":
    sys.exit(main())
