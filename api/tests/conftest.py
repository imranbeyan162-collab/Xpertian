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
os.environ["GROQ_API_KEY"] = ""
os.environ["LIVEKIT_URL"] = "wss://voice.test"
os.environ["LIVEKIT_API_KEY"] = "test-key"
os.environ["LIVEKIT_API_SECRET"] = secrets.token_hex(32)

from app import challenges, security  # noqa: E402
from app.ai import GeneratedQuestion  # noqa: E402
from app.database import Base, SessionLocal, engine  # noqa: E402
from app.models import Challenge  # noqa: E402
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
    names = ", ".join(table.name for table in Base.metadata.sorted_tables)
    with engine.begin() as connection:
        connection.exec_driver_sql(f"TRUNCATE {names} CASCADE")


@pytest.fixture(autouse=True)
def pretend_ai(monkeypatch):
    """The AI is replaced by fixed questions. The first option is always the right one."""

    def quiz(topic, count, difficulty, field=""):
        questions = [GeneratedQuestion(f"What is {n} + {n}?", [str(2 * n), str(2 * n + 1)], 0) for n in range(1, count + 1)]
        return topic, questions

    monkeypatch.setattr(challenges, "generate_quiz", quiz)
    monkeypatch.setattr(challenges, "topic_fits_field", lambda topic, field: "football" not in topic.lower())


@pytest.fixture
def sign_up():
    """Make a new person who is logged in: sign_up("maya")"""
    return lambda username, field="math": Person(username).sign_up(field)


@pytest.fixture
def room(sign_up):
    """Make a waiting room with these people in it. The first one is the host."""

    def build(*names: str, topic: str = "Number theory"):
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
def run_out_the_clock():
    """Move a challenge's start into the past, so its time is up."""

    def expire(code: str):
        with SessionLocal() as db:
            challenge = db.query(Challenge).filter_by(join_code=code).one()
            challenge.started_at -= timedelta(seconds=challenge.duration_seconds + 1)
            db.commit()

    return expire
