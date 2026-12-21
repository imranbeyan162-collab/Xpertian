# api/tests/test_ai.py
"""How we use the AI's replies. The AI itself is pretend here, so these tests are free and never vary."""

import pytest

from app import ai


def question(text: str, answer: str) -> dict:
    return {"text": text, "options": ["1", "2", "3", "4"], "answer": answer}


@pytest.fixture
def asked(monkeypatch):
    """Answer like the AI would: first the writer's questions, then the checker's answers. Returns what we asked."""
    requests = []
    replies = [
        {"title": "Sums", "questions": [question("1 + 1?", "2"), question("1 + 2?", "3"), question("2 + 2?", "4"), question("0 + 1?", "4")]},
        # The checker disagrees about the last one
        {"answers": ["2", "3", "4", "1"]},
    ]

    def pretend(messages, *args, **kwargs):
        requests.append(messages)
        return replies[len(requests) - 1]

    monkeypatch.setattr(ai, "_ask", pretend)
    return requests


def test_questions_the_checker_disagrees_with_are_dropped(asked):
    _, questions = ai.generate_quiz("Sums", 4, "easy")
    assert [q.text for q in questions] == ["1 + 1?", "1 + 2?", "2 + 2?"]
    assert [q.options[q.correct_index] for q in questions] == ["2", "3", "4"]


def test_the_checker_never_sees_the_writers_answers(asked):
    ai.generate_quiz("Sums", 4, "easy")
    assert "answer:" not in asked[1][1]["content"].lower()


def test_the_ai_is_always_told_to_write_in_english(asked):
    ai.generate_quiz("Sums", 4, "easy")
    ai_was_asked_to_write = [asked[0][0]["content"], ai.READER_RULES]
    assert all("Always write the title, the questions and the options in English" in rules for rules in ai_was_asked_to_write)
