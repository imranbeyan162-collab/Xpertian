# api/tests/test_question_time.py
"""How long questions take, and the pause between them. In the first real match every question got 35 seconds,
and more than half of them ran out before anyone could answer."""

import os
import socket
import subprocess
import sys
import time

import psycopg
import pytest

from app import bank, clock
from app.bank import Picked, seconds_of, usual_seconds
from app.clock import GRACE_SECONDS, LONGEST, SHORTEST, seconds_for, seconds_to_choose
from app.database import QUICK_TO_NOTICE, SessionLocal, engine
from app.models import Challenge
from app.recipes import RECIPES, TOP_LEVEL
from app.recipes.base import recipe
from tests.helpers import QUESTIONS

PAUSE = 3
# The time of the recipe the pretend questions come from
TIME = RECIPES["percent_of"].seconds_at(1)


@pytest.fixture
def pause(no_pause, monkeypatch):
    """The real pause between questions."""
    monkeypatch.setattr(clock, "PAUSE_SECONDS", PAUSE)


# ---------- Fair times ----------


def test_every_recipe_has_a_fair_time_at_every_level():
    for made in RECIPES.values():
        assert len(made.seconds) == made.highest - made.lowest + 1, made.key
        for time in made.seconds:
            assert 50 <= SHORTEST <= time <= LONGEST <= 300 and time % 5 == 0, made.key


@pytest.mark.parametrize("seconds", [(), (60,), (60, 70, 80), (35, 60), (60, 900)])
def test_a_recipe_cannot_be_added_without_fair_times(seconds):
    with pytest.raises(ValueError):
        recipe("not_a_real_one", "Numbers", 1, 2, seconds=seconds)(lambda rng, step: ("", 0))
    assert "not_a_real_one" not in RECIPES


def test_the_questions_of_the_first_real_match_get_enough_time():
    def time_of(key):
        return seconds_of(Picked(key, "", "0", 1.0))

    # One step in your head
    assert time_of("angles_at_a_point:1") >= 60 and time_of("equal_sides:1") >= 60
    # Half of 192, minus 52, times 52
    assert time_of("rectangle:1") >= 105
    assert time_of("slanted_shapes:1") >= 70
    # 37 times 37, and 18 times 18 times 15
    assert time_of("circle_size:1") >= 70 and time_of("block_and_tank:1") >= 80


def test_the_time_belongs_to_the_question_not_to_what_the_bank_learned():
    """If players find a question harder than we thought, its level moves, but its own time stays."""
    assert seconds_of(Picked("rectangle:1", "", "0", 1.0)) == seconds_of(Picked("rectangle:1", "", "0", 6.0))


@pytest.mark.parametrize("topic", ["geometry", "math"])
def test_higher_levels_never_get_less_time_on_average(topic):
    usual = [usual_seconds(topic, level) for level in range(1, TOP_LEVEL + 1)]
    assert usual == sorted(usual) and usual[0] >= 60 and usual[-1] >= 240


def test_a_topic_without_recipes_at_a_level_still_has_a_time(monkeypatch):
    monkeypatch.setattr(bank, "RECIPES", {})
    assert SHORTEST <= usual_seconds("geometry", 5) <= LONGEST


def test_written_questions_get_fair_times_too():
    for level in (0.3, 1, 5.5, 10, 14):
        assert SHORTEST <= seconds_for(level, "x") <= seconds_for(level, "x" * 500) <= LONGEST
    assert seconds_of(Picked("ai:0123", "x" * 100, "7", 9.0)) == seconds_for(9.0, "x" * 100) >= 200
    for difficulty in ("easy", "medium", "hard"):
        assert SHORTEST <= seconds_to_choose(difficulty, "Yes?", ["a", "b"]) <= LONGEST


def test_a_real_match_uses_the_times_of_its_recipes(sign_up):
    maya = sign_up("maya")
    code = maya.create_challenge("geometry", count=10)
    maya.post(f"/play/{code}/start")
    with SessionLocal() as db:
        challenge = db.query(Challenge).filter_by(join_code=code).one()
        for question in challenge.questions:
            name, level = question.bank_key.split(":")
            assert question.seconds == RECIPES[name].seconds_at(int(level)) >= 50
        assert challenge.duration_seconds == sum(question.seconds for question in challenge.questions)


# ---------- The pause ----------


def test_a_question_stays_secret_until_the_pause_is_over(pause, room, let_time_pass):
    code, (maya, _) = room("maya", "omar")
    maya.post(f"/play/{code}/start")
    reply = maya.get(f"/play/{code}/game")
    before = reply.json()
    assert before["current"] is None and before["number"] == 1 and PAUSE - 1 < before["opens_in"] <= PAUSE
    assert "What is" not in reply.text and before["question_seconds"] == 0
    let_time_pass(code, PAUSE)
    now = maya.game(code)
    # The pause takes nothing away from the time for the question
    assert now["number"] == 1 and now["current"] and now["opens_in"] == 0 and TIME - 2 < now["question_seconds_left"] <= TIME


def test_late_typing_cannot_land_in_the_next_question(pause, room, let_time_pass):
    code, (maya, omar) = room("maya", "omar")
    maya.post(f"/play/{code}/start")
    let_time_pass(code, PAUSE)
    first = omar.game(code)["current"]
    reply = maya.send(code, first)
    assert reply.status_code == 200 and reply.json()["current"] is None and reply.json()["number"] == 2
    assert "What is" not in reply.text
    # Even someone who found out which question comes next can't answer it yet
    with SessionLocal() as db:
        second = db.query(Challenge).filter_by(join_code=code).one().questions[1]
        next_one = {"id": str(second.id), "text": second.text, "options": second.options}
    assert maya.send(code, next_one).status_code == 409 and maya.skip(code, next_one).status_code == 409
    let_time_pass(code, PAUSE)
    assert maya.send(code, next_one).status_code == 200


def test_the_pause_also_comes_after_time_runs_out(pause, room, let_time_pass):
    code, (maya, _) = room("maya", "omar")
    maya.post(f"/play/{code}/start")
    let_time_pass(code, PAUSE + TIME + GRACE_SECONDS + 1)
    between = maya.game(code)
    assert between["current"] is None and between["number"] == 2 and 1 < between["opens_in"] <= 2
    let_time_pass(code, 2)
    assert TIME - 2 < maya.game(code)["question_seconds_left"] <= TIME


def test_there_is_no_pause_after_the_last_question(pause, room, let_time_pass):
    code, (maya, omar) = room("maya", "omar")
    maya.post(f"/play/{code}/start")
    for person in (maya, omar):
        for number in range(1, QUESTIONS + 1):
            if person is maya:
                let_time_pass(code, PAUSE)
            game = person.game(code)
            assert game["number"] == number and game["current"], (person.username, game)
            assert person.send(code, game["current"]).status_code == 200
            if person is omar and number < QUESTIONS:
                let_time_pass(code, PAUSE)
        if person is maya:
            through = maya.game(code)
            assert through["number"] == 0 and through["opens_in"] == 0 and through["status"] == "live"
    assert maya.game(code)["status"] == "finished"


def test_the_whole_match_lasts_as_long_as_its_questions_and_pauses(pause, room, let_time_pass):
    code, (maya, omar) = room("maya", "omar")
    maya.post(f"/play/{code}/start")
    longest = QUESTIONS * (PAUSE + TIME + GRACE_SECONDS)
    assert longest - 2 <= maya.game(code)["seconds_left"] <= longest
    let_time_pass(code, longest - 2)
    assert maya.game(code)["status"] == "live"
    let_time_pass(code, 2)
    done = maya.game(code)
    assert done["status"] == "finished" and [row["correct"] for row in done["ranking"]] == [0, 0]


# ---------- Quick to notice trouble, and nothing extra for strangers ----------


def test_a_dead_database_line_is_noticed_quickly():
    with engine.connect() as connection:
        used = connection.connection.driver_connection.info.get_parameters()
    assert used["connect_timeout"] == "5" and used["tcp_user_timeout"] == "10000"
    # A place that picks up the phone and then never says a word
    with socket.create_server(("127.0.0.1", 0)) as silent:
        started = time.monotonic()
        with pytest.raises(psycopg.OperationalError):
            psycopg.connect(f"postgresql://nobody@127.0.0.1:{silent.getsockname()[1]}/none", **QUICK_TO_NOTICE)
        assert time.monotonic() - started < 9


LOOK = """
from fastapi.testclient import TestClient
from app.main import app
browser = TestClient(app)
print([browser.get(page).status_code for page in ("/health", "/docs", "/redoc", "/openapi.json")])
"""


@pytest.mark.parametrize("website, status", [("", 404), ("http://localhost:3000", 200)])
def test_the_list_of_everything_the_api_can_do_is_only_there_at_home(website, status):
    found = subprocess.run(
        [sys.executable, "-c", LOOK], env={**os.environ, "WEB_ORIGIN": website}, capture_output=True, text=True, timeout=60
    )
    assert found.stdout.strip().endswith(str([200, status, status, status])), found.stdout + found.stderr
