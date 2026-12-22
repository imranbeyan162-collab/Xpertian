# api/tests/helpers.py
"""A pretend person using the website, shared by the tests."""

import secrets

from fastapi.testclient import TestClient

from app.fields import TOPICS
from app.main import app

PASSWORD = secrets.token_urlsafe(12)
# Every test challenge has this many questions
QUESTIONS = 3


class Person:
    """Someone using the website in their own browser."""

    def __init__(self, username: str):
        self.username = username
        self.email = f"{username}@example.com"
        self.browser = TestClient(app)

    def sign_up(self, field: str = "math"):
        response = self.browser.post(
            "/auth/register",
            json={"email": self.email, "username": self.username, "password": PASSWORD, "field": field},
        )
        assert response.status_code == 201, response.text
        assert self.log_in().status_code == 200
        return self

    def log_in(self, password: str = PASSWORD):
        return self.browser.post("/auth/login", json={"email": self.email, "password": password})

    def get(self, path: str):
        return self.browser.get(path)

    def post(self, path: str, body: dict | None = None):
        return self.browser.post(path, json=body)

    def put(self, path: str, body: dict):
        return self.browser.put(path, json=body)

    def connect_with(self, other: "Person"):
        assert self.post(f"/people/u/{other.username}/connect").status_code == 200
        assert other.post(f"/people/u/{self.username}/accept").json()["relation"] == "connected"

    def create_challenge(self, topic: str = "math", count: int = QUESTIONS) -> str:
        """Make a challenge, walk into its waiting room and return its code.
        The topic is one of ours, like "geometry", or anything else for the AI to write about."""
        door = "from-bank" if topic in TOPICS else "generate"
        response = self.post(f"/challenges/{door}", {"topic": topic, "question_count": count})
        assert response.status_code == 201, response.text
        code = response.json()["join_code"]
        assert self.post("/play/join", {"code": code}).status_code == 200
        return code

    def answer(self, code: str, right: int):
        """Answer every question, one after the other, getting this many of them right."""
        game = self.game(code)
        while game["current"]:
            response = self.send(code, game["current"], game["number"] <= right)
            assert response.status_code == 200, response.text
            game = response.json()

    def game(self, code: str) -> dict:
        response = self.get(f"/play/{code}/game")
        assert response.status_code == 200, response.text
        return response.json()

    def skip(self, code: str, question: dict):
        return self.post(f"/play/{code}/answer", {"question_id": question["id"], "passed": True})

    def send(self, code: str, question: dict, right: bool = True):
        """Answer one of the pretend questions, where question number n is "What is n + n?" """
        body = {"question_id": question["id"]}
        if question["options"]:
            body["chosen_index"] = 0 if right else 1
        else:
            answer = eval(question["text"].split("$")[1])  # noqa: S307  (our own pretend question)
            body["typed"] = str(answer if right else answer + 1)
        return self.post(f"/play/{code}/answer", body)

    def points(self, topic: str = "math") -> int:
        return next(mine["points"] for mine in self.get("/points/me").json()["topics"] if mine["key"] == topic)
