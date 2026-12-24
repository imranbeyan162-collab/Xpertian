# api/tests/test_accounts.py
"""Signing up, logging in, and keeping strangers out."""

import re
import uuid
from datetime import datetime, timedelta, timezone

import jwt
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.security import COOKIE_NAME
from tests.helpers import PASSWORD, Person

# The only things someone can reach without logging in
PUBLIC = {
    ("post", "/auth/register"),
    ("post", "/auth/login"),
    ("post", "/auth/logout"),
    ("get", "/health"),
    ("get", "/db-check"),
    ("get", "/points/fields"),
    ("get", "/invite-links"),
    ("get", "/invite-links/{code}"),
}


def every_door():
    """Every address the API answers on, with made-up values filled in."""
    for path, methods in app.openapi()["paths"].items():
        for method in methods:
            yield method, path


def test_every_private_address_needs_a_login():
    stranger = TestClient(app)
    private = [door for door in every_door() if door not in PUBLIC]
    assert len(private) > 20
    for method, path in private:
        address = re.sub(r"\{(\w+)\}", lambda match: str(uuid.uuid4()) if match[1].endswith("_id") else "ABC234", path)
        response = stranger.request(method, address)
        assert response.status_code == 401, f"{method} {path} let a stranger in: {response.status_code}"


def test_sign_up_then_log_in(sign_up):
    maya = sign_up("Maya_Chen")
    me = maya.get("/auth/me").json()
    assert me["username"] == "maya_chen"
    assert me["field"] == "math"


def test_no_reply_ever_contains_a_password(sign_up):
    maya = sign_up("maya")
    for path in ("/auth/me", "/people/me", "/people/u/maya", "/people/search"):
        text = maya.get(path).text.lower()
        assert "password" not in text and PASSWORD.lower() not in text and "argon2" not in text


def test_wrong_password_and_unknown_email_look_the_same(sign_up):
    maya = sign_up("maya")
    wrong = maya.log_in(password="not-the-password")
    unknown = Person("nobody").log_in()
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json()


def test_email_and_username_can_only_be_used_once(sign_up):
    sign_up("maya")
    again = {"password": PASSWORD, "field": "math"}
    browser = TestClient(app)
    same_name = browser.post("/auth/register", json={**again, "email": "new@example.com", "username": "MAYA"})
    same_email = browser.post("/auth/register", json={**again, "email": "MAYA@example.com", "username": "maya2"})
    assert same_name.status_code == same_email.status_code == 409


def test_logging_out_ends_the_visit(sign_up):
    maya = sign_up("maya")
    assert maya.post("/auth/logout").status_code == 200
    assert maya.get("/auth/me").status_code == 401


def test_login_cookie_is_hidden_from_scripts(sign_up):
    cookie = sign_up("maya").log_in().headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=lax" in cookie


@pytest.mark.parametrize("trick", ["another key", "no signature", "expired"])
def test_fake_passes_are_refused(sign_up, trick):
    from app.security import SECRET_KEY

    maya = sign_up("maya")
    user_id = maya.get("/auth/me").json()["id"]
    later = datetime.now(timezone.utc) + timedelta(days=1)
    if trick == "another key":
        token = jwt.encode({"sub": user_id, "exp": later}, "x" * 40, algorithm="HS256")
    elif trick == "no signature":
        token = jwt.encode({"sub": user_id, "exp": later}, None, algorithm="none")
    else:
        token = jwt.encode({"sub": user_id, "exp": later - timedelta(days=2)}, SECRET_KEY, algorithm="HS256")
    thief = TestClient(app, cookies={COOKIE_NAME: token})
    assert thief.get("/auth/me").status_code == 401


# ---------- Mathematics only ----------


@pytest.mark.parametrize("field", ["software", "science", "medicine", "other", "nonsense"])
def test_only_mathematics_is_open(sign_up, field):
    body = {"email": "new@example.com", "username": "newbie", "password": PASSWORD, "field": field}
    assert TestClient(app).post("/auth/register", json=body).status_code == 422
    assert sign_up("maya").put("/people/me/field", {"field": field}).status_code == 422


def test_the_open_fields_are_only_mathematics():
    assert TestClient(app).get("/points/fields").json() == [{"key": "math", "name": "Mathematics"}]


def test_an_older_account_can_move_to_mathematics(sign_up):
    from app.database import SessionLocal
    from app.models import FieldScore, User

    maya = sign_up("maya")
    with SessionLocal() as db:
        user = db.query(User).filter_by(username="maya").one()
        user.field = "software"
        db.add(FieldScore(user_id=user.id, field="software", points=40, played=2, won=1))
        db.commit()

    assert maya.put("/people/me/field", {"field": "math"}).json()["field_name"] == "Mathematics"
    points = maya.get("/points/me").json()
    assert [(topic["name"], topic["points"], topic["level"]) for topic in points["topics"]] == [("Geometry", 0, 1), ("Mixed maths", 0, 1)]
    # What they won before is still there
    assert [(field["key"], field["points"]) for field in points["others"]] == [("software", 40)]
