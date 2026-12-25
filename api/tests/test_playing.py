# api/tests/test_playing.py
"""Invitations and a live challenge, from the waiting room to the ranking."""

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import jwt
import pytest

from app.clock import GRACE_SECONDS
from app.database import SessionLocal
from app.main import app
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
    live = maya.game(code)
    # Maya is through, but Omar is still playing
    assert live["status"] == "live" and live["current"] is None
    assert live["ranking"] == [] and live["questions"] == []

    omar.answer(code, right=0)
    done = omar.game(code)
    assert done["status"] == "finished"
    assert [question["correct_answer"] for question in done["questions"]] == ["2", "4", "6"]
    assert not any(question["got_it"] for question in done["questions"])


def test_answers_to_your_own_topic_stay_hidden_too(room):
    code, (maya, omar) = room("maya", "omar", topic="Football history")
    maya.post(f"/play/{code}/start")
    question = maya.game(code)["current"]
    assert question["options"] and question["correct_index"] is None and question["got_it"] is None
    maya.answer(code, right=QUESTIONS)
    omar.answer(code, right=1)
    done = omar.game(code)
    assert all(question["correct_index"] == 0 for question in done["questions"])
    assert [question["got_it"] for question in done["questions"]] == [True, False, False]


def test_you_only_ever_get_the_question_in_front_of_you(room):
    code, (maya, _) = room("maya", "omar")
    lobby = maya.post(f"/play/{code}/start").text
    first = maya.get(f"/play/{code}/game")
    assert "What is" not in lobby
    assert first.text.count("What is") == 1 and "1 + 1" in first.text
    second = maya.send(code, first.json()["current"])
    assert second.text.count("What is") == 1 and "2 + 2" in second.text
    assert (second.json()["number"], second.json()["question_count"]) == (2, QUESTIONS)


def test_the_reply_to_an_answer_does_not_say_if_it_was_right(room):
    code, (maya, omar) = room("maya", "omar")
    maya.post(f"/play/{code}/start")
    question = maya.game(code)["current"]
    replies = [maya.send(code, question, right=True).json(), omar.send(code, question, right=False).json()]
    for reply in replies:
        # The clocks differ by a moment, everything else has to be the same
        reply.pop("question_seconds_left"), reply.pop("seconds_left")
    assert replies[0] == replies[1]


def test_you_cannot_go_back_or_ahead(room):
    code, (maya, omar) = room("maya", "omar")
    maya.post(f"/play/{code}/start")
    first = maya.game(code)["current"]
    second = maya.send(code, first, right=False).json()["current"]
    # Changing the first answer, or answering the first one again as a pass
    assert maya.send(code, first, right=True).status_code == 409
    assert maya.skip(code, first).status_code == 409
    # Omar hears from Maya what the second question is, but his isn't open yet
    assert omar.send(code, second).status_code == 409
    maya.answer(code, right=QUESTIONS)
    omar.answer(code, right=0)
    assert [question["got_it"] for question in maya.game(code)["questions"]] == [False, True, True]


def test_answering_twice_at_the_same_moment_counts_once(room):
    code, (maya, _) = room("maya", "omar")
    maya.post(f"/play/{code}/start")
    question = maya.game(code)["current"]
    ready = Barrier(4)

    def send(number):
        ready.wait(timeout=10)
        return maya.send(code, question, right=number % 2 == 0).status_code

    with ThreadPoolExecutor(4) as crowd:
        assert sorted(crowd.map(send, range(4))) == [200, 409, 409, 409]
    assert maya.game(code)["number"] == 2


def test_i_do_not_know_moves_on_and_counts_as_not_right(room):
    code, (maya, omar) = room("maya", "omar")
    maya.post(f"/play/{code}/start")
    reply = maya.skip(code, maya.game(code)["current"])
    assert reply.status_code == 200 and reply.json()["number"] == 2
    maya.answer(code, right=QUESTIONS)
    omar.answer(code, right=QUESTIONS)
    done = maya.game(code)
    assert [question["got_it"] for question in done["questions"]] == [False, True, True]
    assert done["questions"][0]["your_typed"] is None
    assert [(row["username"], row["correct"], row["answered"]) for row in done["ranking"]] == [("omar", 3, 3), ("maya", 2, 2)]


def test_every_question_closes_on_its_own_clock(room, let_time_pass):
    code, (maya, omar) = room("maya", "omar")
    maya.post(f"/play/{code}/start")
    first = maya.game(code)
    # The time of the recipe the pretend questions come from
    assert first["question_seconds"] == 70 and 68 < first["question_seconds_left"] <= 70
    omar.send(code, omar.game(code)["current"])

    # Just inside the time the internet may take
    let_time_pass(code, 70 + GRACE_SECONDS - 0.7)
    assert maya.game(code)["number"] == 1
    let_time_pass(code, 1)
    now = maya.game(code)
    # The second question opened by itself, and its clock runs whether or not she looks
    assert now["number"] == 2 and 68 < now["question_seconds_left"] <= 70
    assert maya.send(code, first["current"]).status_code == 409
    # Omar answered at once, so his second question opened earlier and is closed by now
    let_time_pass(code, 1)
    assert omar.game(code)["number"] == 3


def test_looking_away_does_not_stop_the_clock(room, let_time_pass):
    code, (maya, _) = room("maya", "omar")
    maya.post(f"/play/{code}/start")
    maya.game(code)
    let_time_pass(code, 20)
    for _ in range(3):
        assert maya.game(code)["question_seconds_left"] < 50.5
        maya.post("/play/join", {"code": code})
        maya.log_in()


def test_a_tie_goes_to_whoever_needed_less_time(room, let_time_pass):
    code, (maya, omar) = room("maya", "omar")
    maya.post(f"/play/{code}/start")
    omar.answer(code, right=2)
    let_time_pass(code, 5)
    maya.answer(code, right=2)
    ranking = maya.game(code)["ranking"]
    assert [(row["username"], row["correct"], row["points_change"]) for row in ranking] == [("omar", 2, 100), ("maya", 2, 0)]


def test_a_typing_mistake_does_not_use_up_your_answer(room):
    code, (maya, _) = room("maya", "omar")
    maya.post(f"/play/{code}/start")
    question = maya.game(code)["current"]
    for body in ({"typed": "two"}, {"typed": ""}, {"typed": "1e999999999"}, {"chosen_index": 0}, {}):
        assert maya.post(f"/play/{code}/answer", {"question_id": question["id"], **body}).status_code == 422
    # 2, written another way
    assert maya.post(f"/play/{code}/answer", {"question_id": question["id"], "typed": " 4/2 "}).status_code == 200


def test_no_answers_after_the_clock_stops(room, run_out_the_clock):
    code, (maya, _) = room("maya", "omar")
    maya.post(f"/play/{code}/start")
    question = maya.game(code)["current"]
    run_out_the_clock(code)
    late = maya.send(code, question)
    assert late.status_code == 409 and late.json()["detail"] == "Time's up."
    assert maya.game(code)["status"] == "finished"


# ---------- Topics and levels ----------


def test_nobody_can_choose_a_level_or_a_time(sign_up):
    maya = sign_up("maya")
    wish = {"topic": "geometry", "question_count": 10, "level": 9, "duration_seconds": 9999, "difficulty": "hard"}
    code = maya.post("/challenges/from-bank", wish).json()["join_code"]
    lobby = maya.post("/play/join", {"code": code}).json()
    assert (lobby["title"], lobby["level"], lobby["seconds_each"]) == ("Geometry", 1, 70)
    maya.post(f"/play/{code}/start")
    with SessionLocal() as db:
        questions = db.query(Challenge).filter_by(join_code=code).one().questions
        assert {question.bank_key.split(":")[1] for question in questions} == {"1"}


def test_the_level_follows_your_points_in_that_topic(sign_up, give_points):
    maya = sign_up("maya")
    give_points("maya", "geometry", 2100), give_points("maya", "math", 100)
    seen = {}
    for topic in ("geometry", "math"):
        code = maya.create_challenge(topic, count=10)
        assert maya.get(f"/play/{code}").json()["level"] == (5 if topic == "geometry" else 1)
        maya.post(f"/play/{code}/start")
        with SessionLocal() as db:
            seen[topic] = [question.seconds for question in db.query(Challenge).filter_by(join_code=code).one().questions]
    # Harder questions get more time, and nobody has to ask for it
    assert sum(seen["geometry"]) > 1.4 * sum(seen["math"])


def test_the_level_is_the_average_of_the_room_and_stays_after_the_start(room, give_points):
    code, (maya, omar) = room("maya", "omar", topic="geometry")
    give_points("maya", "geometry", 1000), give_points("omar", "geometry", 1400)
    assert maya.get(f"/play/{code}").json()["level"] == 3
    maya.post(f"/play/{code}/start")
    give_points("maya", "geometry", 4900)
    assert omar.get(f"/play/{code}").json()["level"] == 3


def test_a_level_saved_long_ago_is_ignored(sign_up):
    maya = sign_up("maya")
    code = maya.create_challenge()
    with SessionLocal() as db:
        db.query(Challenge).filter_by(join_code=code).one().level = 9
        db.commit()
    assert maya.get(f"/play/{code}").json()["level"] == 1
    assert maya.post(f"/play/{code}/start").json()["level"] == 1


def test_your_own_topic_is_as_hard_as_your_best_level(sign_up, give_points, monkeypatch):
    from app import challenges

    asked, write = [], challenges.generate_quiz
    monkeypatch.setattr(challenges, "generate_quiz", lambda topic, count, difficulty: asked.append(difficulty) or write(topic, count, difficulty))
    maya = sign_up("maya")
    for points in (0, 2000, 4000):
        give_points("maya", "geometry", points)
        maya.create_challenge("Football history")
    assert asked == ["easy", "medium", "hard"]


@pytest.mark.parametrize("topic", ["software", "physics", "Geometry", "", "science"])
def test_closed_topics_stay_closed(sign_up, topic):
    assert sign_up("maya").post("/challenges/from-bank", {"topic": topic, "question_count": 5}).status_code == 422


def test_the_photo_address_is_gone(sign_up):
    maya = sign_up("maya")
    assert maya.post("/challenges/from-photo", {"photos": ["x" * 200]}).status_code in (404, 405)
    assert not any("photo" in path and "challenge" in path for path in app.openapi()["paths"])


def test_outsiders_cannot_look_at_or_play_in_a_room(sign_up, room):
    code, (maya, _) = room("maya", "omar")
    maya.post(f"/play/{code}/start")
    question = maya.game(code)["current"]
    thief = sign_up("thief")
    assert thief.get(f"/play/{code}").status_code == 403
    assert thief.get(f"/play/{code}/game").status_code == 403
    assert thief.get(f"/play/{code}/voice").status_code == 403
    assert thief.send(code, question).status_code == 403
    assert thief.skip(code, question).status_code == 403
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
    ranking = omar.game(code)["ranking"]
    assert [(row["username"], row["correct"], row["points_change"]) for row in ranking] == [
        ("maya", QUESTIONS, 100),
        ("omar", 1, 0),
    ]
    assert (maya.points(), omar.points()) == (100, 0)


def test_geometry_points_stay_apart_from_mixed_maths(room, give_points):
    code, (maya, omar) = room("maya", "omar", topic="geometry")
    give_points("maya", "math", 3000), give_points("maya", "geometry", 0), give_points("omar", "geometry", 390)
    lobby = maya.get(f"/play/{code}").json()
    assert lobby["points_on"] and (lobby["topic_name"], lobby["points_by_place"]) == ("Geometry", [100, 0])
    maya.post(f"/play/{code}/start")
    maya.answer(code, right=QUESTIONS)
    omar.answer(code, right=0)
    done = maya.game(code)
    assert (done["topic_name"], done["your_total"]) == ("Geometry", 100)
    assert (maya.points("geometry"), maya.points("math")) == (100, 3000)
    # Omar never played Mixed maths, so that's only where they would start
    assert (omar.points("geometry"), omar.points("math")) == (390, 195)


def test_each_player_sees_what_the_game_is_worth_to_them(room, give_points):
    code, (maya, omar) = room("maya", "omar", topic="geometry")
    give_points("maya", "geometry", 2100), give_points("omar", "geometry", 1900)
    assert maya.get(f"/play/{code}").json()["points_by_place"] == [25, -25]
    assert omar.get(f"/play/{code}").json()["points_by_place"] == [50, -25]
    maya.post(f"/play/{code}/start")
    omar.answer(code, right=QUESTIONS)
    maya.answer(code, right=0)
    maya.game(code)
    assert (maya.points("geometry"), omar.points("geometry")) == (2075, 1950)


def test_friends_far_apart_play_just_for_fun(room, give_points):
    code, (maya, omar) = room("maya", "omar", topic="geometry")
    give_points("maya", "geometry", 2000), give_points("omar", "geometry", 1000)
    lobby = maya.get(f"/play/{code}").json()
    assert lobby["points_on"] is False and "apart" in lobby["points_note"] and lobby["points_by_place"] == []
    # The questions sit between the two of them
    assert lobby["level"] == 4
    maya.post(f"/play/{code}/start")
    maya.answer(code, right=0)
    omar.answer(code, right=QUESTIONS)
    assert omar.game(code)["ranking"][0]["points_change"] is None
    assert (maya.points("geometry"), omar.points("geometry")) == (2000, 1000)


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
    assert (maya.points(), omar.points()) == (100, 0)
    assert [topic["played"] for topic in maya.get("/points/me").json()["topics"] if topic["key"] == "math"] == [1]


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
    body = {"topic": "Algebra", "question_count": 3}
    assert maya.post("/challenges/generate", body).status_code == 429
    # Running out of AI challenges doesn't stop you playing our own questions, which have their own limit
    for _ in range(3):
        maya.create_challenge()
    assert maya.post("/challenges/from-bank", {"topic": "geometry", "question_count": 3}).status_code == 429
