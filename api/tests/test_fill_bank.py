# tests/test_fill_bank.py
"""The AI fills the bank ahead of time, and only questions that pass every check get in."""

import pytest

from app import ai, fill_bank
from app.database import SessionLocal
from app.models import BankItem, BankRun

GOOD = {
    "text": "How many whole numbers from $1$ to $100$ are divisible by $7$ but not by $3$?",
    "answer": "10",
    "check": "sum(1 for n in range(1, 101) if n % 7 == 0 and n % 3 != 0)",
}
OTHER = {
    "text": "Two fair dice are rolled. What is the chance that the larger number shown is exactly $4$?",
    "answer": "7/36",
    "check": "sum(1 for a in range(1, 7) for b in range(1, 7) if max(a, b) == 4) / 36",
}


@pytest.fixture
def writer(monkeypatch):
    """Decide what the AI writes, and what its second try answers."""

    def set_up(questions, answers=None, level=9):
        asked = []
        monkeypatch.setattr(ai, "write_for_bank", lambda *details: questions)

        def solve(texts, ladder):
            asked.extend(texts)
            right = {one.get("text"): one.get("answer") for one in questions}
            return [(answer, level) for answer in answers or [right[text] for text in texts]]

        monkeypatch.setattr(ai, "solve_for_bank", solve)
        return asked

    return set_up


def test_a_good_question_gets_in_once(writer):
    asked = writer([GOOD, OTHER])
    first = fill_bank.fill_once(9)
    assert len(first.kept) == 2 and len(asked) == 2
    fill_bank.fill_once(9)
    with SessionLocal() as db:
        items = db.query(BankItem).filter_by(maker="ai").all()
        assert sorted(item.answer for item in items) == ["10", "7/36"]
        assert all(item.difficulty == 9 and item.key == f"ai:{fill_bank.mark_of(item.text)}" for item in items)
        runs = db.query(BankRun).order_by(BankRun.created_at).all()
        assert (runs[0].written, runs[0].kept) == (2, 2)


@pytest.mark.parametrize(
    ("change", "why"),
    [
        ({"answer": "11"}, "calculator"),
        ({"check": "10"}, "try the cases"),
        ({"check": "7 + 3"}, "try the cases"),
        ({"check": "sum(open(n) for n in range(3))"}, "formula failed"),
        ({"check": "sum(1 for n in range(10**9))"}, "formula failed"),
        ({"answer": "about 10"}, "short number"),
        ({"answer": "594594/841"}, "nice number"),
        ({"answer": "12345678901234567890"}, "short number"),
        ({"text": "How many?"}, "too short"),
        ({"text": GOOD["text"] + " $"}, "maths symbols"),
        ({"text": GOOD["text"].replace("whole", "gr\u00fcne")}, "characters"),
    ],
)
def test_a_bad_question_never_gets_in(writer, change, why):
    asked = writer([GOOD | change])
    result = fill_bank.fill_once(9)
    assert result.kept == [] and why in result.dropped[0][1]
    # Questions we can already refuse ourselves don't cost a second request
    assert asked == []
    with SessionLocal() as db:
        assert db.query(BankItem).filter_by(maker="ai").count() == 0


def test_the_second_solver_has_to_agree(writer):
    writer([GOOD, OTHER], answers=["10", "INVALID"])
    result = fill_bank.fill_once(8)
    assert [one["answer"] for one in result.kept] == ["10"]
    assert "disagreed" in result.dropped[0][1]


def test_an_easy_question_is_kept_at_its_real_level(writer):
    writer([GOOD], level=5)
    fill_bank.fill_once(10)
    with SessionLocal() as db:
        assert db.query(BankItem).filter_by(maker="ai").one().difficulty == 5


def test_a_very_easy_question_is_refused(writer):
    writer([GOOD], level=2)
    assert "too easy" in fill_bank.fill_once(10).dropped[0][1]


def test_the_same_question_with_other_numbers_is_refused(writer):
    copy = {
        "text": "How many whole numbers from $1$ to $500$ are divisible by $11$ but not by $5$?",
        "answer": "36",
        "check": "sum(1 for n in range(1, 501) if n % 11 == 0 and n % 5 != 0)",
    }
    writer([GOOD, copy])
    result = fill_bank.fill_once(6)
    assert len(result.kept) == 1 and "too much like" in result.dropped[0][1]


def test_it_stops_at_the_daily_budget_even_when_the_ai_fails(monkeypatch):
    def broken(*_):
        raise ai.AIError("busy")

    monkeypatch.setattr(ai, "write_for_bank", broken)
    for _ in range(3):
        with pytest.raises(ai.AIError):
            fill_bank.fill_once(budget=6)
    assert fill_bank.fill_once(budget=6) is None


def test_it_fills_the_emptiest_level_first(writer):
    writer([])
    with SessionLocal() as db:
        for level in range(4, 11):
            if level != 7:
                for n in range(20):
                    db.add(BankItem(key=f"ai:{level}-{n}", maker="ai", area="Numbers", difficulty=level, text="x", answer="1"))
        db.commit()
        assert fill_bank.emptiest_level(db) == 7


def test_it_never_runs_by_itself_unless_you_ask(monkeypatch):
    for value in ("0", "", "-5", "lots", "1"):
        monkeypatch.setenv("BANK_DAILY_REQUESTS", value)
        assert fill_bank.start_in_background() is False
    monkeypatch.delenv("BANK_DAILY_REQUESTS")
    assert fill_bank.start_in_background() is False
