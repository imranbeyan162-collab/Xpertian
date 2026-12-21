# api/tests/test_playing.py
"""Invitations and a live challenge, from the waiting room to the ranking."""

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import jwt

from app.database import SessionLocal
from app.models import Challenge
from app.points import settle
from tests.helpers import QUESTIONS


# ---------- Getting in ----------


def test_a_code_alone_does_not_let_you_in(sign_up, room):
    code, _ = room("maya")
    assert sign_up("thief").post("/play/join", {"code": code}).status_code == 403


def test_you_can_only_invite_your_connections(sign_up, room):
    code, (maya,) = room("maya")
    sign_up("omar")
    assert maya.post(f"/play/{code}/invite", {"username": "omar"}).status_code == 403


def test_only_the_host_can_invite_and_start(room):
    code, (_, omar) = room("maya", "omar")
    assert omar.post(f"/play/{code}/invite", {"username": "maya"}).status_code == 403
    assert omar.post(f"/play/{code}/start").status_code == 403


def test_an_invitation_belongs_to_one_person(sign_up, room):
    code, (maya,) = room("maya")
    omar, thief = sign_up("omar"), sign_up("thief")
    maya.connect_with(omar)
    maya.post(f"/play/{code}/invite", {"username": "omar"})
    invitation = omar.get("/invitations").json()[0]["id"]
    assert thief.get("/invitations").json() == []
    assert thief.post(f"/invitations/{invitation}/accept").status_code == 404
    assert thief.post(f"/invitations/{invitation}/decline").status_code == 404
    assert omar.post(f"/invitations/{invitation}/accept").json() == {"join_code": code}


def test_declining_keeps_you_out_until_you_are_asked_again(sign_up, room):
    code, (maya,) = room("maya")
    omar = sign_up("omar")
    maya.connect_with(omar)
    maya.post(f"/play/{code}/invite", {"username": "omar"})
    omar.post(f"/invitations/{omar.get('/invitations').json()[0]['id']}/decline")
    assert omar.post("/play/join", {"code": code}).status_code == 403
    maya.post(f"/play/{code}/invite", {"username": "omar"})
    assert omar.post("/play/join", {"code": code}).status_code == 200


def test_nobody_joins_after_the_start(sign_up, room):
    code, (maya, _) = room("maya", "omar")
    late = sign_up("late")
    maya.connect_with(late)
    maya.post(f"/play/{code}/invite", {"username": "late"})
    maya.post(f"/play/{code}/start")
    assert late.post("/play/join", {"code": code}).status_code == 409


# ---------- Playing ----------


def test_answers_stay_hidden_until_the_end(room):
    code, (maya, omar) = room("maya", "omar")
    # No questions before the start, not even for the host who made it
    assert maya.get(f"/play/{code}/game").status_code == 409
    assert "What is" not in maya.get("/challenges/mine").text + maya.get(f"/play/{code}").text

    maya.post(f"/play/{code}/start")
    maya.answer(code, right=QUESTIONS)
    live = maya.get(f"/play/{code}/game").json()
    assert live["status"] == "live"
    assert live["ranking"] == []
    for secret in ("correct_index", "correct_answer", "got_it"):
        assert all(question[secret] is None for question in live["questions"])

    omar.answer(code, right=0)
    done = omar.get(f"/play/{code}/game").json()
    assert done["status"] == "finished"
    assert [question["correct_answer"] for question in done["questions"]] == ["2", "4", "6"]
    assert not any(question["got_it"] for question in done["questions"])


def test_answers_to_your_own_topic_stay_hidden_too(room):
    code, (maya, omar) = room("maya", "omar", topic="Football history")
    maya.post(f"/play/{code}/start")
    maya.answer(code, right=QUESTIONS)
    live = maya.get(f"/play/{code}/game").json()
    assert all(question["correct_index"] is None and question["got_it"] is None for question in live["questions"])
    omar.answer(code, right=1)
    done = omar.get(f"/play/{code}/game").json()
    assert all(question["correct_index"] == 0 for question in done["questions"])
    assert [question["got_it"] for question in done["questions"]] == [True, False, False]


def test_the_reply_to_an_answer_does_not_say_if_it_was_right(room):
    code, (maya, _) = room("maya", "omar")
    maya.post(f"/play/{code}/start")
    first, second, _ = maya.get(f"/play/{code}/game").json()["questions"]
    right, wrong = maya.send(code, first, right=True), maya.send(code, second, right=False)
    assert right.json() == wrong.json() == {"saved": True}


def test_an_answer_cannot_be_changed(room):
    code, (maya, _) = room("maya", "omar")
    maya.post(f"/play/{code}/start")
    question = maya.get(f"/play/{code}/game").json()["questions"][0]
    assert maya.send(code, question, right=False).status_code == 200
    assert maya.send(code, question, right=True).status_code == 409


def test_a_typing_mistake_does_not_use_up_your_answer(room):
    code, (maya, _) = room("maya", "omar")
    maya.post(f"/play/{code}/start")
    question = maya.get(f"/play/{code}/game").json()["questions"][0]
    for body in ({"typed": "two"}, {"typed": ""}, {"typed": "1e999999999"}, {"chosen_index": 0}, {}):
        assert maya.post(f"/play/{code}/answer", {"question_id": question["id"], **body}).status_code == 422
    # 2, written another way
    assert maya.post(f"/play/{code}/answer", {"question_id": question["id"], "typed": " 4/2 "}).status_code == 200


def test_no_answers_after_the_clock_stops(room, run_out_the_clock):
    code, (maya, _) = room("maya", "omar")
    maya.post(f"/play/{code}/start")
    question = maya.get(f"/play/{code}/game").json()["questions"][0]
    run_out_the_clock(code)
    late = maya.send(code, question)
    assert late.status_code == 409 and late.json()["detail"] == "Time's up."


def test_outsiders_cannot_look_at_or_play_in_a_room(sign_up, room):
    code, (maya, _) = room("maya", "omar")
    maya.post(f"/play/{code}/start")
    question = maya.get(f"/play/{code}/game").json()["questions"][0]
    thief = sign_up("thief")
    assert thief.get(f"/play/{code}").status_code == 403
    assert thief.get(f"/play/{code}/game").status_code == 403
    assert thief.get(f"/play/{code}/voice").status_code == 403
    assert thief.send(code, question).status_code == 403
    report = {"question_id": question["id"], "reason": "wrong_answer"}
    assert thief.post(f"/play/{code}/report", report).status_code == 403


def test_voice_is_off_while_questions_are_running(room):
    code, (maya, _) = room("maya", "omar")
    before = maya.get(f"/play/{code}/voice").json()["token"]
    maya.post(f"/play/{code}/start")
    assert maya.get(f"/play/{code}/voice").status_code == 409
    # The pass is for this room only, for the microphone only, and holds no email
    claims = jwt.decode(before, options={"verify_signature": False})
    assert claims["video"]["room"].endswith("-lobby")
    assert claims["video"]["canPublishSources"] == ["microphone"]
    assert "@" not in str(claims)


# ---------- Points at the end ----------


def test_the_winner_gains_and_nobody_goes_below_zero(room):
    code, (maya, omar) = room("maya", "omar")
    maya.post(f"/play/{code}/start")
    maya.answer(code, right=QUESTIONS)
    omar.answer(code, right=1)
    ranking = omar.get(f"/play/{code}/game").json()["ranking"]
    assert [(row["username"], row["correct"], row["points_change"]) for row in ranking] == [
        ("maya", QUESTIONS, 10),
        ("omar", 1, 0),
    ]
    assert (maya.points(), omar.points()) == (10, 0)


def test_points_are_given_once_even_if_everyone_asks_together(room, run_out_the_clock):
    code, (maya, omar) = room("maya", "omar")
    maya.post(f"/play/{code}/start")
    maya.answer(code, right=QUESTIONS)
    run_out_the_clock(code)
    with SessionLocal() as db:
        challenge_id = db.query(Challenge.id).filter_by(join_code=code).scalar()

    crowd_size = 8
    ready = Barrier(crowd_size)

    def ask(_):
        with SessionLocal() as db:
            # Nobody goes until everyone is here, so the requests really do collide
            ready.wait(timeout=10)
            settle(db, challenge_id)

    with ThreadPoolExecutor(crowd_size) as crowd:
        list(crowd.map(ask, range(crowd_size)))
    assert (maya.points(), omar.points()) == (10, 0)
    assert maya.get("/points/me").json()["current"]["played"] == 1


def test_your_own_topic_gives_no_points(room):
    code, (maya, omar) = room("maya", "omar", topic="Number theory")
    lobby = maya.post(f"/play/{code}/start").json()
    assert lobby["points_on"] is False and "own questions" in lobby["points_note"]
    maya.answer(code, right=QUESTIONS)
    omar.answer(code, right=0)
    assert maya.points() == 0


def test_nobody_can_make_unlimited_challenges(sign_up, monkeypatch):
    from app import challenges

    monkeypatch.setattr(challenges, "DAILY_LIMIT", 2)
    monkeypatch.setattr(challenges, "BANK_DAILY_LIMIT", 3)
    maya = sign_up("maya")
    maya.create_challenge("Algebra")
    maya.create_challenge("Algebra")
    body = {"topic": "Algebra", "question_count": 3, "difficulty": "easy", "duration_seconds": 60}
    assert maya.post("/challenges/generate", body).status_code == 429
    # Running out of AI challenges doesn't stop you playing our own questions, which have their own limit
    for _ in range(3):
        maya.create_challenge()
    body = {"question_count": 3, "duration_seconds": 60}
    assert maya.post("/challenges/from-bank", body).status_code == 429
