# tests/test_bank.py
"""The question bank: the right level, never the same question twice, and learning how hard questions are."""

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from random import Random
from threading import Barrier

import pytest

from app.bank import (
    chance_right,
    lessons,
    level_for,
    level_of_group,
    mark_of,
    pick_questions,
    remember,
    step_size,
)
from app.database import SessionLocal
from app.fields import TOPICS
from app.models import BankItem, Challenge, Question, SeenQuestion, User
from app.recipes import RECIPES


@pytest.fixture
def players(sign_up):
    """Two people, by their id in the database."""
    sign_up("maya"), sign_up("omar")
    with SessionLocal() as db:
        return [db.query(User.id).filter_by(username=name).scalar() for name in ("maya", "omar")]


def write(count: int, difficulty: float, maker: str = "ai") -> list[str]:
    """Put written questions in the bank, like the AI does."""
    texts = [f"Written question {n} at {difficulty}" for n in range(count)]
    with SessionLocal() as db:
        for text in texts:
            db.add(BankItem(key=f"{maker}:{mark_of(text)}", maker=maker, area="Numbers", difficulty=difficulty, text=text, answer="7"))
        db.commit()
    return texts


# ---------- Levels ----------


def test_points_decide_the_level():
    assert [level_for(points) for points in (0, 499, 500, 2000, 4499, 4500, 5000, 90000)] == [1, 1, 2, 5, 9, 10, 10, 10]
    assert level_of_group([1900, 2100]) == 5


def test_2000_and_5000_points_never_share_a_level(players):
    write(20, 5), write(20, 10)
    with SessionLocal() as db:
        middle = [q.difficulty for _ in range(15) for q in pick_questions(db, "math", players, level_for(2000), 10)]
        top = [q.difficulty for _ in range(15) for q in pick_questions(db, "math", players, level_for(5000), 10)]
    assert 4 <= min(middle) and max(middle) <= 6
    assert min(top) >= 9


@pytest.mark.parametrize("topic", TOPICS)
@pytest.mark.parametrize("level", range(1, 11))
def test_a_game_has_ten_different_kinds_of_question(players, topic, level):
    with SessionLocal() as db:
        for _ in range(3):
            picked = pick_questions(db, topic, players, level, 10)
            kinds = [question.key.split(":")[0] for question in picked]
            assert len(picked) == len(set(kinds)) == 10
            assert [q.difficulty for q in picked] == sorted(q.difficulty for q in picked)
            # Every one of them really is at this level
            assert all(q.difficulty == level for q in picked)


def areas_of(picked) -> Counter:
    return Counter(RECIPES[question.key.split(":")[0]].area for question in picked)


@pytest.mark.parametrize("level", range(1, 11))
def test_geometry_has_only_geometry(players, level):
    with SessionLocal() as db:
        assert areas_of(pick_questions(db, "geometry", players, level, 20)) == {"Geometry": 20}


@pytest.mark.parametrize("level", range(1, 11))
def test_mixed_maths_stays_mixed(players, level):
    """Geometry has the most kinds of questions by far, and still gets no more than its share."""
    with SessionLocal() as db:
        for _ in range(5):
            areas = areas_of(pick_questions(db, "math", players[:1], level, 10))
            assert len(areas) >= 3 and areas["Geometry"] <= 4, areas


def test_written_questions_never_get_into_geometry(players):
    write(20, 9)
    with SessionLocal() as db:
        assert areas_of(pick_questions(db, "geometry", players, 9, 10)) == {"Geometry": 10}


# ---------- Never twice ----------


@pytest.mark.parametrize("topic", TOPICS)
def test_nobody_sees_a_question_twice(players, topic):
    maya, omar = players
    seen: dict = {maya: Counter(), omar: Counter()}
    rng = Random(1)
    with SessionLocal() as db:
        for game in range(60):
            # Sometimes alone, sometimes together: a shared game must be new for both
            room = [[maya, omar], [maya], [omar]][game % 3]
            texts = [question.text for question in pick_questions(db, topic, room, 1, 10, rng)]
            remember(db, room, texts)
            for person in room:
                seen[person].update(texts)
        db.commit()
    for person in players:
        assert len(seen[person]) == 400 and max(seen[person].values()) == 1


def test_a_small_recipe_that_runs_out_is_skipped(players, monkeypatch):
    from app import bank
    from app.recipes import Made

    real = bank.make
    # This recipe only knows one question
    monkeypatch.setattr(bank, "make", lambda key, step, rng: Made("Only one", 1) if key == "percent_of" else real(key, step, rng))
    with SessionLocal() as db:
        remember(db, players[:1], ["Only one"])
        for _ in range(5):
            picked = pick_questions(db, "math", players, 1, 10)
            assert len(picked) == 10 and "Only one" not in [question.text for question in picked]


def test_a_real_game_remembers_what_its_players_saw(sign_up):
    maya = sign_up("maya")
    texts = []
    for _ in range(4):
        code = maya.create_challenge(count=10)
        assert maya.post(f"/play/{code}/start").status_code == 200
        with SessionLocal() as db:
            texts += [question.text for question in db.query(Challenge).filter_by(join_code=code).one().questions]
    assert len(set(texts)) == 40
    with SessionLocal() as db:
        assert db.query(SeenQuestion).count() == 40


def test_pressing_start_twice_at_once_picks_one_set(sign_up):
    maya = sign_up("maya")
    code = maya.create_challenge(count=5)
    ready = Barrier(4)

    def press(_):
        ready.wait(timeout=10)
        return maya.post(f"/play/{code}/start").status_code

    with ThreadPoolExecutor(4) as crowd:
        assert sorted(crowd.map(press, range(4))) == [200, 409, 409, 409]
    with SessionLocal() as db:
        assert db.query(Question).count() == 5


# ---------- Written questions ----------


def test_written_questions_are_shared_once_and_never_shown_to_someone_alone(players):
    texts = set(write(12, 9))
    with SessionLocal() as db:
        alone = pick_questions(db, "math", players[:1], 9, 10)
        assert not texts & {question.text for question in alone}

        first = pick_questions(db, "math", players, 9, 10)
        assert {question.text for question in first} <= texts
        remember(db, players[:1], [question.text for question in first])
        second = {question.text for question in pick_questions(db, "math", players, 9, 10)}
        assert len(second & texts) == 2 and not second & {question.text for question in first}


def test_two_people_reporting_a_written_question_removes_it(room, monkeypatch):
    from app import play
    from app.bank import Picked

    text = write(1, 5)[0]
    key = f"ai:{mark_of(text)}"
    code, (maya, omar) = room("maya", "omar")
    monkeypatch.setattr(play, "pick_questions", lambda *_: [Picked(key, f"{text}{n}", "7", 5) for n in range(3)])
    maya.post(f"/play/{code}/start")
    report = {"question_id": maya.game(code)["current"]["id"], "reason": "wrong_answer"}
    assert maya.post(f"/play/{code}/report", report).status_code == 409

    for person in (maya, omar):
        while question := person.game(code)["current"]:
            person.post(f"/play/{code}/answer", {"question_id": question["id"], "typed": "7"})
    questions = maya.game(code)["questions"]

    def retired():
        with SessionLocal() as db:
            return db.get(BankItem, key).retired

    # One person can't remove a question alone, however often they try
    for question in questions:
        for _ in range(2):
            assert maya.post(f"/play/{code}/report", report | {"question_id": question["id"]}).status_code == 200
    assert not retired()
    assert maya.get(f"/play/{code}/game").json()["questions"][0]["reported"] is True
    assert omar.get(f"/play/{code}/game").json()["questions"][0]["reported"] is False
    omar.post(f"/play/{code}/report", report)
    assert retired()


# ---------- Learning how hard questions are ----------


def test_players_get_about_60_percent_right_at_their_level():
    for level in (1, 5, 10):
        assert chance_right(level, level) == pytest.approx(0.6)
    assert chance_right(5, 3) > 0.85 and chance_right(5, 7) < 0.25


def test_all_right_or_all_wrong_teaches_nothing():
    difficulties = {n: float(n) for n in range(1, 6)}
    assert lessons(difficulties, dict.fromkeys(difficulties, True)) == {}
    assert lessons(difficulties, dict.fromkeys(difficulties, False)) == {}


def test_misplaced_questions_find_their_level():
    """100 questions at guessed levels, 30 of them 3 levels off. Pretend players of every strength play them,
    and the bank never knows how strong anyone is."""
    rng = Random(3)
    real = {n: rng.uniform(2, 9) for n in range(100)}
    guess = {n: real[n] + rng.gauss(0, 0.4) for n in real}
    wrong = list(range(30))
    for n in wrong:
        guess[n] = real[n] + (3 if real[n] < 5.5 else -3)
    tries = Counter()
    before = sum(abs(guess[n] - real[n]) for n in wrong) / len(wrong)
    for _ in range(2500):
        level = rng.uniform(1, 10)
        near = sorted(guess, key=lambda n: abs(guess[n] - level) + rng.random())[:10]
        answers = {n: rng.random() < chance_right(level, real[n]) for n in near}
        for n, push in lessons({n: guess[n] for n in near}, answers).items():
            guess[n] += step_size(tries[n]) * push
        tries.update(near)
    after = sum(abs(guess[n] - real[n]) for n in wrong) / len(wrong)
    assert before == pytest.approx(3) and after < 1
    assert sum(abs(guess[n] - real[n]) for n in real) / len(real) < 0.8


def test_a_finished_game_teaches_the_bank_once(sign_up):
    maya = sign_up("maya")
    code = maya.create_challenge(count=5)
    maya.post(f"/play/{code}/start")
    with SessionLocal() as db:
        answers = {str(question.id): question.answer for question in db.query(Question)}
    for number in range(5):
        question = maya.game(code)["current"]
        typed = answers[question["id"]] if number < 3 else "-987654"
        assert maya.post(f"/play/{code}/answer", {"question_id": question["id"], "typed": typed}).status_code == 200
    for _ in range(3):
        maya.get(f"/play/{code}/game")
    with SessionLocal() as db:
        played = db.query(BankItem).filter(BankItem.tries > 0).all()
        assert len(played) == 5 and sum(item.rights for item in played) == 3
        assert all(item.tries == 1 for item in played)
        assert any(item.difficulty != round(item.difficulty) for item in played)
