# api/app/fill_bank.py
"""Has the AI write questions for the bank ahead of time, so nobody waits for the AI during a game.

A question only gets in when three answers agree: the AI's own, our calculator working out its formula,
and a second AI request that solves the question without seeing the answer. That second request also says how
hard the question really is, because the AI often calls an easy question hard.

Run it by hand:   python -m app.fill_bank 9        (one round of level 9 questions)
Or let the API do it a little at a time, all day: set BANK_DAILY_REQUESTS=70 in api/.env.
Without that setting it never runs by itself, because every round uses some of the AI allowance."""

import ast
import logging
import os
import random
import re
import sys
import threading
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select, text
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app import ai
from app.bank import WRITTEN_SHARE, mark_of
from app.database import SessionLocal
from app.formula import FormulaError, work_out
from app.models import BankItem, BankRun
from app.numbers import read_number, write_number
from app.recipes import TOP_LEVEL
from app.recipes.base import is_nice

logger = logging.getLogger("app.fill_bank")

QUESTIONS_PER_RUN = 3
# One request to write the questions and one to solve them again
REQUESTS_PER_RUN = 2
# Two questions sharing this much of their wording are the same question with other numbers
TOO_ALIKE = 0.75
# Any number works, as long as nothing else in this database uses the same one
RUN_LOCK = 712_001

ABOUT = {
    4: "a good 14-year-old can solve it with one clear idea.",
    5: "a good 15-year-old needs two steps that aren't obvious straight away.",
    6: "like the middle questions of a national school contest.",
    7: "like the last questions of a national school contest.",
    8: "like the first half of the AIME, the second round of the American contests.",
    9: "like the second half of the AIME. Only a few people in a big school could solve it.",
    10: "like the last questions of the AIME. It needs two ideas put together, and the obvious way in is too slow.",
}
# What each level feels like. The writer sees the ones around its level, and the solver grades against all of them.
LADDER = {
    1: "What is $15\\%$ of $80$?",
    2: "Solve $5x - 7 = 2x + 11$.",
    3: "Two workers finish a job alone in $6$ and $3$ hours. How many hours do they need together?",
    4: "How many whole numbers from $1$ to $300$ are divisible by $4$ or by $6$?",
    5: "How many positive divisors does $720$ have?",
    6: "How many odd three-digit numbers have three different digits?",
    7: "How many ways are there to put $5$ different books on $3$ different shelves so that no shelf is empty?",
    8: "How many whole numbers from $1$ to $1000$ have an odd number of divisors that are multiples of $3$?",
    9: "How many ordered pairs $(a, b)$ of whole numbers from $1$ to $60$ make $a \\cdot b$ a square number?",
    10: "A word of length $10$ uses only the letters A, B and C, never has two equal letters next to each other, and has exactly $4$ letters A. How many such words are there?",
}
THEMES = {
    "Numbers": ["divisibility and remainders", "divisors of a number", "digits of numbers", "whole-number solutions of an equation", "greatest common divisors", "powers and what they leave behind"],
    "Algebra": ["sequences built from earlier terms", "sums with a hidden pattern", "polynomials with whole-number roots", "functions of whole numbers", "largest or smallest possible values"],
    "Counting": ["arrangements with a rule", "choosing a group with conditions", "paths and steps", "sets and their subsets", "colourings of a small pattern", "words made from a few letters"],
    "Chance": ["dice and cards", "drawing without putting back", "random whole numbers", "a small game with fair turns"],
    "Shapes": ["triangles with whole-number sides", "points with whole-number coordinates", "rectangles and squares in a grid", "areas on a grid"],
}


@dataclass
class Round:
    """What happened to each question in one round."""

    kept: list[dict] = field(default_factory=list)
    dropped: list[tuple[str, str]] = field(default_factory=list)


def words_of(question: str) -> set[str]:
    """The words of a question without its numbers, to see whether two questions are really the same."""
    return set(re.findall(r"[a-z]+", question.casefold()))


def alike(one: str, other: str) -> bool:
    a, b = words_of(one), words_of(other)
    return bool(a | b) and len(a & b) / len(a | b) >= TOO_ALIKE


def tries_cases(formula: str) -> bool:
    """Whether a formula goes through cases. A bare number or a short sum would only repeat the AI's own idea."""
    try:
        return any(isinstance(part, ast.comprehension) for part in ast.walk(ast.parse(formula.strip(), mode="eval")))
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        return False


def problem_with(raw: dict, known: list[str]) -> str:
    """Why a question can't be used, or nothing when it passes every check we can do ourselves."""
    question, formula = str(raw.get("text", "")).strip(), str(raw.get("check", ""))
    if not 20 <= len(question) <= 500:
        return "too short or too long"
    if not question.isascii():
        return "strange characters"
    if question.count("$") % 2 or question.count("{") != question.count("}"):
        return "broken maths symbols"
    answer = read_number(str(raw.get("answer", "")))
    if answer is None or len(write_number(answer)) > 16:
        return "the answer isn't a short number"
    if not is_nice(answer, TOP_LEVEL):
        return "the answer isn't a nice number"
    if any(alike(question, other) for other in known):
        return "too much like one we have"
    if not tries_cases(formula):
        return "the formula doesn't try the cases"
    try:
        if work_out(formula) != answer:
            return "our calculator found another answer"
    except FormulaError as problem:
        return f"the formula failed: {problem}"
    return ""


def write_round(level: int, theme: str, known: list[str], count: int = QUESTIONS_PER_RUN) -> Round:
    """Write some questions and keep the ones where all three answers agree. Each one is kept at the level
    the second solver gave it, not the level we asked for."""
    result = Round()
    good: list[dict] = []
    examples = [LADDER[step] for step in (level, min(level + 1, 10)) if step in LADDER]
    for raw in ai.write_for_bank(count, level, ABOUT[level], examples, theme, known[-12:]):
        question = str(raw.get("text", "")).strip()
        if problem := problem_with(raw, known + [one["text"] for one in good]):
            result.dropped.append((question, problem))
        else:
            good.append({"text": question, "answer": write_number(read_number(str(raw["answer"])))})
    if not good:
        return result
    solutions = ai.solve_for_bank([one["text"] for one in good], LADDER)
    for one, (second, real_level) in zip(good, solutions, strict=True):
        if read_number(second) != read_number(one["answer"]):
            result.dropped.append((one["text"], "the second solver disagreed"))
        elif real_level < min(ABOUT):
            result.dropped.append((one["text"], "too easy: recipes already cover that level"))
        else:
            result.kept.append(one | {"difficulty": float(min(real_level, 10))})
    return result


# ---------- Saving ----------


def daily_requests() -> int:
    """How many AI requests a day the API may use by itself. 0 means never."""
    try:
        return max(0, int(os.getenv("BANK_DAILY_REQUESTS", "0")))
    except ValueError:
        return 0


def claim_run(db: Session, level: int | None, budget: int | None) -> BankRun | None:
    """Write down that a round is starting, unless today's budget is used up. The lock makes two copies
    of the API take turns here, and failed rounds count too, because they also cost requests."""
    db.execute(text("SELECT pg_advisory_xact_lock(:lock)"), {"lock": RUN_LOCK})
    if budget is not None:
        one_day_ago = datetime.now(timezone.utc) - timedelta(days=1)
        runs = db.scalar(select(func.count()).select_from(BankRun).where(BankRun.created_at >= one_day_ago))
        if (runs + 1) * REQUESTS_PER_RUN > budget:
            db.rollback()
            return None
    run = BankRun(level=level or emptiest_level(db))
    db.add(run)
    db.commit()
    return run


def emptiest_level(db: Session) -> int:
    """The level that runs out first: the fewest questions, compared with how many its games use."""
    rows = db.execute(
        select(func.round(BankItem.difficulty), func.count())
        .where(BankItem.maker != "code", BankItem.retired.is_(False))
        .group_by(func.round(BankItem.difficulty))
    ).all()
    have = {int(level): count for level, count in rows}
    return min(WRITTEN_SHARE, key=lambda level: (have.get(level, 0) / WRITTEN_SHARE[level], -level))


def fill_once(level: int | None = None, budget: int | None = None) -> Round | None:
    """One round: write, check and save. Returns nothing when today's budget is used up."""
    with SessionLocal() as db:
        run = claim_run(db, level, budget)
        if run is None:
            return None
        level, run_id = run.level, run.id
        area = random.choice(list(THEMES))
        known = list(
            db.scalars(
                select(BankItem.text).where(BankItem.maker != "code", BankItem.area == area).order_by(BankItem.created_at)
            )
        )
    # The database isn't kept waiting while the AI thinks
    result = write_round(level, random.choice(THEMES[area]), known)
    with SessionLocal() as db:
        for one in result.kept:
            db.execute(
                insert(BankItem)
                .values(key=f"ai:{mark_of(one['text'])}", maker="ai", area=area, **one)
                .on_conflict_do_nothing(index_elements=["key"])
            )
        saved = db.get(BankRun, run_id)
        saved.written, saved.kept = len(result.kept) + len(result.dropped), len(result.kept)
        db.commit()
    return result


def start_in_background() -> bool:
    """Fill the bank a little at a time while the API runs, if BANK_DAILY_REQUESTS says so."""
    budget = daily_requests()
    if budget < REQUESTS_PER_RUN:
        return False
    pause = 86_400 / (budget // REQUESTS_PER_RUN)

    def work():
        while True:
            try:
                fill_once(budget=budget)
            except Exception as problem:
                # One bad round must never stop the next one. Only the kind is written down, never the details.
                logger.warning("Filling the bank didn't work this time: %s", type(problem).__name__)
            threading.Event().wait(pause)

    threading.Thread(target=work, name="fill-bank", daemon=True).start()
    return True


if __name__ == "__main__":
    wanted = int(sys.argv[1]) if len(sys.argv) > 1 else None
    if wanted is not None and wanted not in ABOUT:
        sys.exit(f"The AI writes levels {min(ABOUT)} to {max(ABOUT)}.")
    outcome = fill_once(wanted)
    print(f"Kept {len(outcome.kept)}, dropped {len(outcome.dropped)}.")
    for dropped_text, why in outcome.dropped:
        print(f"- {why}: {dropped_text[:100]}")
