# api/tests/test_online.py
"""The website and the API behind one address, like it runs online."""
import importlib
import sys

import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def site(tmp_path, monkeypatch):
    website = tmp_path / "out"
    (website / "_next" / "static").mkdir(parents=True)
    # Next.js makes a folder and a page with the same name
    (website / "people").mkdir()
    (website / "challenges").mkdir()
    for name, text in {
        "index.html": "front page",
        "people.html": "people page",
        "challenges/new.html": "new challenge",
        "404.html": "nothing here",
        "people/__next._tree.txt": "a piece of the page",
        "_next/static/app.js": "let points = 0; " * 200,
    }.items():
        (website / name).write_text(text)
    (tmp_path / "secret.txt").write_text("not for you")
    monkeypatch.setenv("WEBSITE_DIR", str(website))
    sys.modules.pop("app.online", None)
    yield TestClient(importlib.import_module("app.online").app, follow_redirects=False)
    sys.modules.pop("app.online", None)


@pytest.mark.parametrize(
    "address, status, text",
    [
        ("/", 200, "front page"),
        ("/people", 200, "people page"),
        ("/people/", 200, "people page"),
        ("/people?q=omar", 200, "people page"),
        ("/challenges/new", 200, "new challenge"),
        ("/people/__next._tree.txt", 200, "a piece of the page"),
        ("/nobody", 404, "nothing here"),
        ("/people/nobody", 404, "nothing here"),
        ("/challenges", 404, "nothing here"),
        ("/missing.js", 404, "nothing here"),
    ],
)
def test_every_page_has_its_address(site, address, status, text):
    answer = site.get(address)
    assert (answer.status_code, answer.text) == (status, text)
    assert answer.headers["cache-control"] == "no-cache"


@pytest.mark.parametrize(
    "address",
    ["/../secret.txt", "/%2e%2e/secret.txt", "/..%2fsecret.txt", "/..%5csecret.txt", "/people/..%2f..%2fsecret.txt", "/%00", "/a%00.txt"],
)
def test_nothing_outside_the_website_can_be_read(site, address):
    answer = site.get(address)
    assert answer.status_code == 404
    assert "not for you" not in answer.text


def test_the_api_lives_under_api(site):
    assert site.get("/api/health").json() == {"status": "ok"}
    assert site.get("/api/auth/me").status_code == 401
    # A wrong address of the API answers like the API, not with a page
    assert site.get("/api/nothing").json() == {"detail": "Not Found"}
    assert site.post("/people").status_code == 405


def test_answers_are_safe(site):
    for address in ("/", "/nobody", "/api/health", "/api/auth/me"):
        headers = site.get(address).headers
        assert headers["x-frame-options"] == "DENY"
        assert headers["x-content-type-options"] == "nosniff"
        assert headers["referrer-policy"] == "same-origin"
    # What the API says about one person must never be kept for the next one
    assert site.get("/api/auth/me").headers["cache-control"] == "no-store"


def test_files_that_never_change_are_kept_and_small(site):
    answer = site.get("/_next/static/app.js")
    assert "immutable" in answer.headers["cache-control"]
    assert answer.headers["content-encoding"] == "gzip"
    assert site.get("/_next/static/missing.js").headers["cache-control"] == "no-cache"


def test_joining_and_logging_in_work_under_one_address(site):
    person = {"email": "maya@example.com", "username": "maya", "password": "practice-only-2026", "field": "math"}
    assert site.post("/api/auth/register", json=person).status_code == 201
    assert site.post("/api/auth/login", json=person).status_code == 200
    assert site.get("/api/auth/me").json()["username"] == "maya"
