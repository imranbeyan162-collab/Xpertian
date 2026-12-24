# api/tests/test_record.py
"""What a profile shows about someone's matches."""

import pytest

from app import points
from app.database import SessionLocal
from app.models import Challenge


@pytest.fixture
def match(easy_questions):
    """Play one whole challenge. rights says how many each player gets right, the host first."""

    def play(people: list, rights: tuple, topic: str = "geometry") -> str:
        host, *guests = people
        code = host.create_challenge(topic)
        for guest in guests:
            assert host.post(f"/play/{code}/invite", {"username": guest.username}).status_code == 200
            assert guest.post("/play/join", {"code": code}).status_code == 200
        assert host.post(f"/play/{code}/start").status_code == 200
        for person, right in zip(people, rights, strict=True):
            person.answer(code, right)
        return code

    return play


@pytest.fixture
def friends(sign_up):
    """People who are all connected to the first one."""

    def make(*names: str) -> list:
        people = [sign_up(name) for name in names]
        for other in people[1:]:
            people[0].connect_with(other)
        return people

    return make


def record(viewer, of: str) -> dict:
    response = viewer.get(f"/people/u/{of}/record")
    assert response.status_code == 200, response.text
    return response.json()


def test_a_record_counts_the_opponents_you_beat(friends, match, sign_up):
    maya, omar, lina = people = friends("maya", "omar", "lina")
    match(people, (2, 3, 1))
    match([maya, omar], (3, 0))
    # A stranger sees it too. Second of three beat 1 of 2, and first of two beat 1 of 1.
    [geometry] = record(sign_up("sara"), "maya")["topics"]
    assert (geometry["key"], geometry["name"]) == ("geometry", "Geometry")
    assert (geometry["beaten"], geometry["met"]) == (2, 3)
    assert geometry["latest"] == [{"place": 1, "players": 2}, {"place": 2, "players": 3}]
    assert geometry["points"] == maya.points("geometry")
    assert [(one["beaten"], one["met"]) for one in record(maya, "lina")["topics"]] == [(0, 2)]


def test_you_and_them_are_seen_from_your_own_side(friends, match):
    maya, omar, lina = people = friends("maya", "omar", "lina")
    match(people, (2, 3, 1))
    match([maya, omar], (3, 0), topic="math")
    match([maya, lina], (3, 0))
    # The match without Omar doesn't count, and every topic does
    assert record(maya, "omar")["versus"] == {"matches": 2, "won": 1, "lost": 1}
    assert record(lina, "maya")["versus"] == {"matches": 2, "won": 0, "lost": 2}
    assert record(maya, "lina")["versus"] == {"matches": 2, "won": 2, "lost": 0}
    assert record(maya, "maya")["versus"] is None


def test_a_tie_is_a_win_for_nobody(room, run_out_the_clock):
    code, (maya, omar) = room("maya", "omar")
    maya.post(f"/play/{code}/start")
    run_out_the_clock(code)
    # Nobody looked at the result, and the profile still knows about it
    seen = record(maya, "omar")
    assert seen["versus"] == {"matches": 1, "won": 0, "lost": 0}
    for name in ("maya", "omar"):
        [topic] = record(maya, name)["topics"]
        assert (topic["beaten"], topic["met"], topic["latest"]) == (0, 1, [{"place": 1, "players": 2}])


def test_players_below_a_tie_keep_their_place(friends, match, monkeypatch):
    monkeypatch.setattr(points, "finished_at", lambda challenge, participant: challenge.started_at)
    maya, omar, lina = people = friends("maya", "omar", "lina")
    match(people, (3, 3, 1))
    places = {person.username: record(maya, person.username)["topics"][0]["latest"][0]["place"] for person in people}
    assert places == {"maya": 1, "omar": 1, "lina": 3}


def test_only_topics_played_for_points_are_shown_best_first(friends, match, give_points):
    maya, omar = people = friends("maya", "omar")
    assert record(omar, "maya") == {"topics": [], "versus": {"matches": 0, "won": 0, "lost": 0}}
    # Their own topic is just for fun
    match(people, (3, 0), topic="Chess openings")
    assert record(omar, "maya")["topics"] == []
    match(people, (3, 0), topic="math")
    assert [topic["key"] for topic in record(omar, "maya")["topics"]] == ["math"]
    give_points("maya", "geometry", 1620)
    assert [(topic["key"], topic["points"], topic["level"]) for topic in record(omar, "maya")["topics"]] == [
        ("geometry", 1620, 4),
        ("math", 100, 1),
    ]


def test_only_the_latest_five_places_are_shown(friends, match, monkeypatch):
    monkeypatch.setattr(points, "DAILY_PAIR_LIMIT", 100)
    monkeypatch.setattr(points, "MOST_APART", 100_000)
    maya, omar = people = friends("maya", "omar")
    for right in (0, 3, 3, 3, 0, 3):
        match(people, (right, 1))
    [geometry] = record(maya, "maya")["topics"]
    assert [finish["place"] for finish in geometry["latest"]] == [1, 2, 1, 1, 1]
    assert (geometry["beaten"], geometry["met"]) == (4, 6)
    assert record(omar, "maya")["versus"] == {"matches": 6, "won": 2, "lost": 4}


def test_the_latest_match_is_the_one_played_last(friends, match):
    """Points can be handed out late, when someone finally looks. That must not change the order."""
    people = friends("maya", "omar")
    codes = [match(people, (0, 1)), match(people, (3, 1))]
    with SessionLocal() as db:
        for code in reversed(codes):
            points.settle(db, db.query(Challenge).filter_by(join_code=code).one().id)
    assert [finish["place"] for finish in record(people[1], "maya")["topics"][0]["latest"]] == [1, 2]


def test_waiting_matches_are_counted_in_the_order_they_were_played(friends, match, give_points):
    """At 950 points, winning first and losing after ends at 1,025. The other way round it's 1,050."""
    maya, omar = people = friends("maya", "omar")
    give_points("maya", "geometry", 950)
    give_points("omar", "geometry", 950)
    codes = [match(people, (3, 0)), match(people, (0, 3))]
    with SessionLocal() as db:
        # Write the first match again, so the database would hand it out last
        first = db.query(Challenge).filter_by(join_code=codes[0]).one()
        first.title = "Geometry, written again"
        db.commit()
    assert record(omar, "maya")["topics"][0]["points"] == 1025


def test_only_members_can_look(sign_up):
    maya = sign_up("maya")
    assert maya.get("/people/u/nobody/record").status_code == 404
    maya.browser.cookies.clear()
    assert maya.get("/people/u/maya/record").status_code == 401


def test_challenging_someone_from_their_profile(friends, sign_up):
    """The Challenge button invites them before the host has walked into the waiting room."""
    maya, omar = friends("maya", "omar")
    code = maya.post("/challenges/from-bank", {"topic": "geometry", "question_count": 3}).json()["join_code"]
    assert maya.post(f"/play/{code}/invite", {"username": "omar"}).status_code == 200
    [invitation] = omar.get("/invitations").json()
    assert omar.post(f"/invitations/{invitation['id']}/accept").json()["join_code"] == code
    sign_up("sara")
    assert maya.post(f"/play/{code}/invite", {"username": "sara"}).status_code == 403
