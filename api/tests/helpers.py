# api/tests/helpers.py
"""A pretend person using the website, shared by the tests."""

import secrets

from fastapi.testclient import TestClient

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

    def create_challenge(self, topic: str = "Number theory") -> str:
        """Make a challenge, walk into its waiting room and return its code."""
        response = self.post(
            "/challenges/generate",
            {"topic": topic, "question_count": QUESTIONS, "difficulty": "easy", "duration_seconds": 60},
        )
        assert response.status_code == 201, response.text
        code = response.json()["join_code"]
        assert self.post("/play/join", {"code": code}).status_code == 200
        return code

    def answer(self, code: str, right: int):
        """Answer every question, getting this many of them right."""
        for number, question in enumerate(self.get(f"/play/{code}/game").json()["questions"]):
            body = {"question_id": question["id"], "chosen_index": 0 if number < right else 1}
            assert self.post(f"/play/{code}/answer", body).status_code == 200

    def points(self) -> int:
        return self.get("/points/me").json()["current"]["points"]
