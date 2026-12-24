# api/tests/test_invite_links.py
"""Getting into Xpertia with a friend's link, and keeping everyone else out."""

from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier

import pytest
from fastapi.testclient import TestClient

from app import door
from app.database import SessionLocal
from app.main import app
from app.models import User
from tests.helpers import PASSWORD, Person


@pytest.fixture(autouse=True)
def closed(monkeypatch):
    monkeypatch.setattr(door, "INVITE_ONLY", True)


def knock(name: str, invite: str | None = None):
    """Try to sign up, with or without a link."""
    body = {"email": f"{name}@example.com", "username": name, "password": PASSWORD, "field": "math"}
    if invite is not None:
        body["invite"] = invite
    return TestClient(app).post("/auth/register", json=body)


def link_of(person: Person) -> str:
    return person.get("/invite-links/mine").json()["code"]


def join(name: str, code: str) -> Person:
    assert knock(name, code).status_code == 201
    person = Person(name)
    assert person.log_in().status_code == 200
    return person


def test_only_the_first_person_gets_in_without_a_link(sign_up):
    stranger = TestClient(app)
    assert stranger.get("/invite-links").json() == {"link_needed": False}
    sign_up("maya")
    assert stranger.get("/invite-links").json() == {"link_needed": True}
    for invite in (None, "", "abc", "MadeUpCode22"):
        refused = knock("omar", invite)
        assert refused.status_code == 403, refused.text
    assert "invite link" in knock("omar").json()["detail"]


def test_a_link_brings_you_in_and_connects_you(sign_up):
    maya = sign_up("maya")
    code = link_of(maya)
    assert link_of(maya) == code
    omar = join("omar", code)
    assert omar.get("/people/u/maya").json()["relation"] == "connected"
    assert [person["username"] for person in maya.get("/people/connections").json()["connected"]] == ["omar"]
    assert maya.get("/invite-links/mine").json() == {"code": code, "joined": 1}
    # Omar has another link, and nobody wins points for inviting
    assert link_of(omar) != code
    assert (maya.points(), omar.points()) == (0, 0)


def test_the_link_only_shows_a_name(sign_up):
    maya = sign_up("maya")
    code = link_of(maya)
    assert TestClient(app).get(f"/invite-links/{code}").json() == {"username": "maya", "name": "maya"}
    maya.put("/people/me", {"display_name": "Maya Chen", "headline": "", "bio": "", "interests": []})
    assert TestClient(app).get(f"/invite-links/{code}").json()["name"] == "Maya Chen"
    assert TestClient(app).get("/invite-links/MadeUpCode22").status_code == 404


def test_a_new_link_stops_the_old_one(sign_up):
    maya = sign_up("maya")
    old = link_of(maya)
    join("omar", old)
    new = maya.post("/invite-links/mine/renew").json()
    assert new["code"] != old and new["joined"] == 1
    assert knock("lina", old).status_code == 403
    assert TestClient(app).get(f"/invite-links/{old}").status_code == 404
    join("lina", new["code"])


def test_a_link_in_the_wrong_hands_only_brings_in_a_few(sign_up, monkeypatch):
    monkeypatch.setattr(door, "DAILY_LIMIT", 2)
    code = link_of(sign_up("maya"))
    ready = Barrier(5)

    def rush(number):
        ready.wait(timeout=10)
        return knock(f"guest{number}", code).status_code

    with ThreadPoolExecutor(5) as crowd:
        assert sorted(crowd.map(rush, range(5))) == [201, 201, 403, 403, 403]
    with SessionLocal() as db:
        for guest in db.query(User).filter(User.invited_by_id.is_not(None)):
            guest.created_at -= timedelta(days=1)
        db.commit()
    assert knock("lina", code).status_code == 201


def test_without_a_link_nobody_finds_out_who_has_an_account(sign_up):
    sign_up("maya")
    assert knock("maya").json() == knock("nobody").json()


def test_a_taken_name_uses_up_nothing(sign_up):
    maya = sign_up("maya")
    assert knock("maya", link_of(maya)).status_code == 409
    assert maya.get("/invite-links/mine").json()["joined"] == 0


def test_the_door_can_be_opened_for_everyone(sign_up, monkeypatch):
    monkeypatch.setattr(door, "INVITE_ONLY", False)
    maya = sign_up("maya")
    assert TestClient(app).get("/invite-links").json() == {"link_needed": False}
    assert knock("omar").status_code == 201
    assert knock("sara", "MadeUpCode22").status_code == 201
    # A friend's link still connects them
    assert join("lina", link_of(maya)).get("/people/u/maya").json()["relation"] == "connected"
