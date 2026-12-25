# api/tests/conftest.py
"""Every test runs against a throwaway Postgres that starts with the tests and is deleted afterwards.
The real database, the AI and the voice service from api/.env are never used."""

import os
import secrets
import tempfile
from datetime import timedelta
from urllib.parse import urlsplit

import pixeltable_pgserver
import pytest
from argon2 import PasswordHasher

_folder = tempfile.mkdtemp(prefix="xpertia-test-db-")
_server = pixeltable_pgserver.get_server(_folder, cleanup_mode="delete")
# Nothing here needs to survive a power cut, so skip the slow, careful writing to disk
for setting in ("fsync", "synchronous_commit", "full_page_writes"):
    _server.psql(f"ALTER SYSTEM SET {setting} = off")
_server.psql("SELECT pg_reload_conf()")

# These must be set before the app is imported. Settings that already exist win over api/.env.
os.environ["DATABASE_URL"] = _server.get_uri()
os.environ["SECRET_KEY"] = secrets.token_hex(32)
os.environ["COOKIE_SECURE"] = "false"
# Most tests aren't about getting in. test_invite_links.py closes the door again.
os.environ["INVITE_ONLY"] = "false"
os.environ["GROQ_API_KEY"] = ""
os.environ["BANK_DAILY_REQUESTS"] = "0"
os.environ["LIVEKIT_URL"] = "wss://voice.test"
os.environ["LIVEKIT_API_KEY"] = "test-key"
os.environ["LIVEKIT_API_SECRET"] = secrets.token_hex(32)

from app import challenges, clock, play, security  # noqa: E402
from app.ai import GeneratedQuestion  # noqa: E402
from app.bank import Picked, add_recipes  # noqa: E402
from app.clock import GRACE_SECONDS  # noqa: E402
from app.database import Base, SessionLocal, engine  # noqa: E402
from app.models import Challenge, FieldScore, User  # noqa: E402
from tests.helpers import Person  # noqa: E402

# The last safety check: the tests empty every table, so they must only ever see the throwaway database
if engine.url.host not in (None, "127.0.0.1", "localhost") or engine.url.port != urlsplit(_server.get_uri()).port:
    raise RuntimeError("The tests are not connected to the throwaway database. Stopping before anything is deleted.")


# Scrambling a password is slow on purpose. The tests sign up many people, so they use a light version.
security._hasher = PasswordHasher(time_cost=1, memory_cost=8, parallelism=1)


def pytest_sessionfinish():
    engine.dispose()
    _server.cleanup()


@pytest.fixture(autouse=True)
def empty_tables():
    """Every test starts with nobody signed up."""
    yield
    # Deleting a few rows is much quicker than TRUNCATE, which makes new files for every table
    with engine.begin() as connection:
        for table in reversed(Base.metadata.sorted_tables):
            connection.execute(table.delete())
    with SessionLocal() as db:
        add_recipes(db)


@pytest.fixture(autouse=True)
def pretend_ai(monkeypatch):
    """The AI is replaced by fixed questions. The first option is always the right one."""

    def quiz(topic, count, difficulty):
        questions = [GeneratedQuestion(f"What is {n} + {n}?", [str(2 * n), str(2 * n + 1)], 0) for n in range(1, count + 1)]
        return topic, questions

    monkeypatch.setattr(challenges, "generate_quiz", quiz)


@pytest.fixture(autouse=True)
def no_pause(monkeypatch):
    """Most tests answer one question right after the other. test_question_time.py puts the pause back."""
    monkeypatch.setattr(clock, "PAUSE_SECONDS", 0)


@pytest.fixture
def easy_questions(monkeypatch):
    """The bank hands out "What is 1 + 1?", "What is 2 + 2?" and so on, so tests know the answers."""

    def pick(db, topic, user_ids, level, count):
        return [Picked("percent_of:1", f"What is ${n} + {n}$?", str(2 * n), 1.0) for n in range(1, count + 1)]

    monkeypatch.setattr(play, "pick_questions", pick)


@pytest.fixture
def sign_up():
    """Make a new person who is logged in: sign_up("maya")"""
    return lambda username, field="math": Person(username).sign_up(field)


@pytest.fixture
def room(sign_up, easy_questions):
    """Make a waiting room with these people in it. The first one is the host.
    With one of our topics the questions come from the bank. With any other, the AI writes them."""

    def build(*names: str, topic: str = "math"):
        people = [sign_up(name) for name in names]
        host = people[0]
        code = host.create_challenge(topic)
        for guest in people[1:]:
            host.connect_with(guest)
            assert host.post(f"/play/{code}/invite", {"username": guest.username}).status_code == 200
            assert guest.post("/play/join", {"code": code}).status_code == 200
        return code, people

    return build


@pytest.fixture
def let_time_pass():
    """Move a running challenge into the past, as if this many seconds went by."""

    def wait(code: str, seconds: float):
        with SessionLocal() as db:
            challenge = db.query(Challenge).filter_by(join_code=code).one()
            challenge.started_at -= timedelta(seconds=seconds)
            for participant in challenge.participants:
                for answer in participant.answers:
                    answer.answered_at -= timedelta(seconds=seconds)
            db.commit()

    return wait


@pytest.fixture
def run_out_the_clock(let_time_pass):
    """Let so much time pass that every question is over for everyone."""

    def expire(code: str):
        with SessionLocal() as db:
            questions = db.query(Challenge).filter_by(join_code=code).one().questions
            seconds = sum(question.seconds + GRACE_SECONDS for question in questions)
        let_time_pass(code, seconds + 1)

    return expire


@pytest.fixture
def give_points():
    """Give someone points in a topic, as if they had won them: give_points("maya", "geometry", 1200)"""

    def give(username: str, topic: str, points: int):
        with SessionLocal() as db:
            user = db.query(User).filter_by(username=username).one()
            score = db.query(FieldScore).filter_by(user_id=user.id, field=topic).one_or_none()
            if score is None:
                score = FieldScore(user_id=user.id, field=topic, played=1, won=1)
                db.add(score)
            score.points = points
            db.commit()

    return give
