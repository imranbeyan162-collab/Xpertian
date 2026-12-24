# api/tests/test_points_limits.py
"""Where someone starts in a new topic, and how many point challenges a day count."""

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest

from app import points


@pytest.fixture
def friends(sign_up, easy_questions):
    """People who are all connected to the first one."""

    def make(*names: str) -> list:
        people = [sign_up(name) for name in names]
        for other in people[1:]:
            people[0].connect_with(other)
        return people

    return make


@pytest.fixture
def wait_together():
    """Everyone in one waiting room. The first person is the host."""

    def enter(people: list, topic: str = "geometry") -> str:
        host, *guests = people
        code = host.create_challenge(topic)
        for guest in guests:
            assert host.post(f"/play/{code}/invite", {"username": guest.username}).status_code == 200
            assert guest.post("/play/join", {"code": code}).status_code == 200
        return code

    return enter


def start(host, code: str) -> dict:
    response = host.post(f"/play/{code}/start")
    assert response.status_code == 200, response.text
    return response.json()


def mine(person, topic: str) -> dict:
    return next(one for one in person.get("/points/me").json()["topics"] if one["key"] == topic)


# ---------- Starting points ----------


def test_a_new_topic_starts_at_half_of_your_best(friends, wait_together, give_points):
    maya, omar = friends("maya", "omar")
    give_points("maya", "geometry", 801)
    before = mine(maya, "math")
    assert (before["points"], before["level"], before["played"], before["start_from"]) == (400, 1, 0, "Geometry")
    # Nobody else has points anywhere, so Omar starts at 0 like before
    assert (mine(omar, "math")["points"], mine(omar, "math")["start_from"]) == (0, "")

    code = wait_together([maya, omar], "math")
    assert start(maya, code)["points_on"] is True
    maya.answer(code, 3)
    omar.answer(code, 0)
    after = mine(maya, "math")
    assert (after["points"], after["played"], after["start_from"]) == (500, 1, "")
    assert omar.points("math") == 0
    # Geometry itself didn't change, and what it does later has no say in Mixed maths any more
    assert maya.points("geometry") == 801
    give_points("maya", "geometry", 3000)
    assert maya.points("math") == 500


def test_the_start_is_never_above_1000(friends, give_points):
    [maya] = friends("maya")
    for best, start_at, level in ((1, 0, 1), (1999, 999, 2), (2000, 1000, 3), (4730, 1000, 3)):
        give_points("maya", "geometry", best)
        assert (mine(maya, "math")["points"], mine(maya, "math")["level"]) == (start_at, level)


def test_losing_your_first_match_counts_from_the_start(friends, wait_together, give_points):
    people = maya, omar = friends("maya", "omar")
    give_points("maya", "geometry", 2400)
    give_points("omar", "geometry", 2400)
    code = wait_together(people, "math")
    assert start(maya, code)["points_by_place"] == [50, -25]
    maya.answer(code, 0)
    omar.answer(code, 3)
    assert (maya.points("math"), omar.points("math")) == (975, 1050)


def test_your_start_decides_who_is_close_enough(friends, wait_together, give_points):
    people = maya, _ = friends("maya", "omar")
    give_points("maya", "geometry", 900)
    room = maya.post("/play/join", {"code": wait_together(people, "math")}).json()
    assert room["points_on"] is False and "400 apart" in room["points_note"]
    give_points("omar", "geometry", 300)
    code = wait_together(people, "math")
    assert start(maya, code)["points_on"] is True


# ---------- Daily limits ----------


def test_starting_many_at_once_does_not_get_around_the_pair_limit(friends, wait_together):
    people = maya, _ = friends("maya", "omar")
    codes = [wait_together(people) for _ in range(5)]
    # Nobody has answered anything yet, so no points have been handed out
    assert [start(maya, code)["points_on"] for code in codes] == [True] * 3 + [False] * 2


def test_from_2000_points_five_a_day_count(friends, wait_together, give_points, let_time_pass):
    maya, *others = friends("maya", "omar", "lina", "sara")
    for person in (maya, *others):
        give_points(person.username, "geometry", 2100)
    assert mine(maya, "geometry")["left_today"] == 5
    codes = []
    for number, other in enumerate([others[0], others[0], others[1], others[1], others[2]], start=1):
        codes.append(wait_together([maya, other]))
        assert start(maya, codes[-1])["points_on"] is True
        assert mine(maya, "geometry")["left_today"] == 5 - number
    maya.answer(codes[0], 3)
    others[0].answer(codes[0], 0)
    assert mine(maya, "geometry")["left_today"] == 0

    sixth = start(maya, wait_together([maya, others[2]]))
    assert sixth["points_on"] is False and "5 point challenges" in sixth["points_note"]
    # It counts for whoever plays, not for whoever invites
    others[2].connect_with(others[1])
    assert mine(others[2], "geometry")["left_today"] == 4
    assert start(others[2], wait_together([others[2], others[1]]))["points_on"] is True
    # A day later they count again
    for code in codes:
        let_time_pass(code, 24 * 60 * 60)
    assert mine(maya, "geometry")["left_today"] == 5
    assert start(maya, wait_together([maya, others[2]]))["points_on"] is True


def test_under_2000_points_there_is_no_daily_total(friends, wait_together, give_points):
    maya, *others = friends("maya", "omar", "lina")
    for person in (maya, *others):
        give_points(person.username, "geometry", 1900)
    for other in others * 3:
        code = wait_together([maya, other])
        assert start(maya, code)["points_on"] is True
        maya.answer(code, 0)
        other.answer(code, 1)
    assert mine(maya, "geometry")["left_today"] is None
    # What they played below 2,000 doesn't use up their five
    give_points("maya", "geometry", 2050)
    assert mine(maya, "geometry")["left_today"] == 5
    # And a topic where they have fewer points stays free
    assert mine(maya, "math")["left_today"] is None


def test_starting_at_the_same_moment_does_not_get_around_a_limit(friends, wait_together, monkeypatch):
    monkeypatch.setattr(points, "DAILY_PAIR_LIMIT", 1)
    people = maya, _ = friends("maya", "omar")
    codes = [wait_together(people) for _ in range(4)]
    ready = Barrier(len(codes))

    def go(code):
        ready.wait(timeout=10)
        return start(maya, code)["points_on"]

    with ThreadPoolExecutor(len(codes)) as crowd:
        assert sorted(crowd.map(go, codes)) == [False, False, False, True]
