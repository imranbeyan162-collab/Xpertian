# api/tests/test_people.py
"""Profiles, photos and connections."""

import base64

import pytest


def test_connecting_takes_a_yes_from_both(sign_up):
    maya, omar = sign_up("maya"), sign_up("omar")
    assert maya.post("/people/u/omar/connect").json()["relation"] == "request_sent"
    # Asking doesn't connect you, and you can't accept your own request
    assert maya.post("/people/u/omar/accept").status_code == 404
    assert omar.get("/people/connections").json()["received"][0]["username"] == "maya"
    assert omar.post("/people/u/maya/accept").json()["relation"] == "connected"
    assert maya.get("/people/connections").json()["connected"][0]["username"] == "omar"


def test_removing_a_connection_removes_it_for_both(sign_up):
    maya, omar = sign_up("maya"), sign_up("omar")
    maya.connect_with(omar)
    assert omar.post("/people/u/maya/remove").json()["relation"] == "none"
    assert maya.get("/people/connections").json()["connected"] == []


def test_you_cannot_connect_with_yourself(sign_up):
    assert sign_up("maya").post("/people/u/maya/connect").status_code == 400


def test_strangers_never_see_your_email_or_if_you_are_online(sign_up):
    maya, omar = sign_up("maya"), sign_up("omar")
    omar.get("/auth/me")
    seen = maya.get("/people/u/omar")
    assert "omar@example.com" not in seen.text and "email" not in seen.json()
    assert seen.json()["online"] is False
    maya.connect_with(omar)
    assert maya.get("/people/u/omar").json()["online"] is True


def test_search_treats_symbols_as_plain_text(sign_up):
    maya = sign_up("maya")
    sign_up("omar")
    assert [person["username"] for person in maya.get("/people/search?q=oma").json()] == ["omar"]
    # In a database, % means "anything". Here it must not.
    assert maya.get("/people/search?q=%25").json() == []


@pytest.mark.parametrize(
    "data",
    [b"<script>alert(1)</script>" * 10, b"\x89PNG" + b"0" * 200, b"\xff\xd8\xff" + b"0" * 300_001 + b"\xff\xd9"],
    ids=["a web page", "not a JPEG", "too big"],
)
def test_bad_photos_are_refused(sign_up, data):
    photo = base64.b64encode(data).decode()
    maya = sign_up("maya")
    assert maya.put("/people/me/avatar", {"photo": photo}).status_code == 422
    assert maya.get("/people/u/maya/avatar").status_code == 404


def test_a_photo_can_only_ever_be_a_picture(sign_up):
    maya, omar = sign_up("maya"), sign_up("omar")
    picture = b"\xff\xd8\xff" + b"0" * 200 + b"\xff\xd9"
    assert maya.put("/people/me/avatar", {"photo": base64.b64encode(picture).decode()}).status_code == 200
    seen = omar.get("/people/u/maya/avatar")
    assert seen.content == picture
    assert seen.headers["content-type"] == "image/jpeg"
    assert seen.headers["x-content-type-options"] == "nosniff"
