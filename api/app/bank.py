# api/app/bank.py
"""The question bank. It picks questions at the players' level that none of them has seen before,
and learns from every game how hard each question really is.

Two kinds of things are in the bank:
- recipes (see app/recipes), which make a new question every time, so they never run out
- written questions, by the AI or later by experts, which each player gets only once"""

import hashlib
import math
import random
from collections import Counter
from dataclasses import dataclass

from sqlalchemy import case, func, select, tuple_, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.clock import seconds_for
from app.fields import TOPICS
from app.models import BankItem, Challenge, Question, SeenQuestion
from app.numbers import write_number
from app.recipes import RECIPES, TOP_LEVEL, make

# Every 500 points is one level: 0 to 499 is level 1, 2,000 is level 5, and 4,500 and up is level 10
POINTS_PER_LEVEL = 500
# How much of a game is written questions, when the bank has enough of them that nobody in the room has seen
WRITTEN_SHARE = {4: 0.3, 5: 0.4, 6: 0.5, 7: 0.6, 8: 0.8, 9: 1.0, 10: 1.0}
# Players get about 60% right at their own level
RIGHT_AT_YOUR_LEVEL = 0.6
# How quickly that changes: two levels easier is about 88% right, two levels harder about 23%
STEEPNESS = 0.8
# Picking stops here even if something is badly wrong, so a game can never freeze the server
MAX_ROUNDS = 60


@dataclass(frozen=True)
class Picked:
    """One question chosen for a game."""

    key: str
    text: str
    answer: str
    difficulty: float
    # The drawing that goes with it, if it has one
    drawing: dict | None = None


@dataclass(frozen=True)
class Near:
    """A recipe that could be used in a game, and how many levels away from the players it is."""

    name: str
    step: int
    difficulty: float
    distance: int


# ---------- Levels ----------


def level_for(points: float) -> int:
    """The level someone plays at with this many points, from 1 to 10."""
    return max(1, min(TOP_LEVEL, 1 + int(points // POINTS_PER_LEVEL)))


def level_of_group(scores: list[int]) -> int:
    """The level a group plays at: the level of their average points."""
    return level_for(sum(scores) / len(scores)) if scores else 1


# ---------- Filling the bank with recipes ----------


def add_recipes(db: Session) -> None:
    """Make sure every recipe is in the bank at each of its levels. Safe to run again and again:
    what the bank has learned is kept."""
    rows = [
        {
            "key": f"{recipe.key}:{level}",
            "maker": "code",
            "area": recipe.area,
            "difficulty": float(level),
        }
        for recipe in RECIPES.values()
        for level in range(recipe.lowest, recipe.highest + 1)
    ]
    db.execute(insert(BankItem).values(rows).on_conflict_do_nothing(index_elements=["key"]))
    db.commit()


# ---------- Picking questions ----------


def mark_of(text: str) -> str:
    """A short fingerprint of a question, the same whatever the spaces and capital letters."""
    return hashlib.sha256(" ".join(text.casefold().split()).encode()).hexdigest()[:32]


def seen_among(db: Session, user_ids: list, marks: list[str]) -> set[str]:
    """Which of these questions at least one of these people has seen. It looks up every person and question
    as a pair, so it stays quick for someone who has seen a hundred thousand questions."""
    pairs = [(user_id, mark) for user_id in user_ids for mark in marks]
    return set(db.scalars(select(SeenQuestion.mark).where(tuple_(SeenQuestion.user_id, SeenQuestion.mark).in_(pairs))))


def pick_written(db: Session, topic: str, user_ids: list, level: int, count: int) -> list[Picked]:
    """Written questions near this level that nobody in the room has seen. Only mixed maths has them."""
    if count <= 0 or TOPICS[topic].area:
        return []
    items = db.scalars(
        select(BankItem)
        .where(BankItem.maker != "code", BankItem.retired.is_(False))
        .where(func.abs(BankItem.difficulty - level) <= 1)
        .where(
            ~select(SeenQuestion.mark)
            # The part of the key after "ai:" is the question's fingerprint
            .where(SeenQuestion.user_id.in_(user_ids), SeenQuestion.mark == func.split_part(BankItem.key, ":", 2))
            .exists()
        )
        .order_by(func.abs(BankItem.difficulty - level) > 0.5, func.random())
        .limit(count)
    ).all()
    return [Picked(item.key, item.text, item.answer, item.difficulty) for item in items]


def mix_areas(items: list[Near], used: Counter) -> list[Near]:
    """Put the recipes in an order where every area gets its turn, whichever area has the most recipes.
    used says how many questions each area already has in this game."""
    turns = Counter(used)
    order = []
    for item in items:
        area = RECIPES[item.name].area
        turns[area] += 1
        order.append((item.distance, turns[area]))
    return [item for _, item in sorted(zip(order, items), key=lambda pair: pair[0])]


def pick_made(db: Session, topic: str, user_ids: list, level: int, count: int, rng: random.Random) -> list[Picked]:
    """New questions from recipes near this level. Each recipe is used once per game, unless the game
    asks for more questions than there are recipes nearby."""
    if count <= 0:
        return []
    only = TOPICS[topic].area
    rows = db.execute(
        select(BankItem.key, BankItem.difficulty).where(BankItem.maker == "code", BankItem.retired.is_(False))
    ).all()
    ready = []
    for key, difficulty in rows:
        name, step = key.split(":")
        if name in RECIPES and (not only or RECIPES[name].area == only):
            now_at = max(1, min(TOP_LEVEL, round(difficulty)))
            ready.append(Near(name, int(step), difficulty, abs(now_at - level)))

    picked: list[Picked] = []
    texts: set[str] = set()
    used: set[str] = set()
    areas: Counter = Counter()
    reach = 0
    for _ in range(MAX_ROUNDS):
        if len(picked) >= count:
            break
        # Start with this level, then look one level further away each time we run short
        near = [item for item in ready if item.distance <= reach and item.name not in used]
        if not near:
            if reach >= TOP_LEVEL:
                used.clear()
                reach = 1
                continue
            reach += 1
            continue
        rng.shuffle(near)
        near.sort(key=lambda item: item.distance)
        # One recipe can be there at two levels. Use it once, at the nearest one.
        once = list({item.name: item for item in reversed(near)}.values())[::-1]
        chosen = mix_areas(once, areas)[: count - len(picked)]

        # Make one of each and ask the database which ones somebody has seen. Those get eight more tries,
        # and if every one of them is seen too, that recipe has run out for these players.
        used.update(item.name for item in chosen)
        for tries in (1, 8):
            versions = {item: [make(item.name, item.step, rng) for _ in range(tries)] for item in chosen}
            seen = seen_among(db, user_ids, [mark_of(made.text) for some in versions.values() for made in some])
            again = []
            for item, some in versions.items():
                new = next((made for made in some if mark_of(made.text) not in seen | texts), None)
                if new is None:
                    again.append(item)
                    continue
                texts.add(mark_of(new.text))
                areas[RECIPES[item.name].area] += 1
                picked.append(Picked(f"{item.name}:{item.step}", new.text, write_number(new.answer), item.difficulty, new.drawing))
            chosen = again
            if not chosen:
                break
    return picked


def pick_questions(
    db: Session, topic: str, user_ids: list, level: int, count: int, rng: random.Random | None = None
) -> list[Picked]:
    """The questions for one game about this topic, easiest first. Nobody in user_ids has seen any of them."""
    rng = rng or random.SystemRandom()
    # Someone playing alone gets questions from recipes only. Written ones are rare, so they're kept for real games,
    # and nobody can open an empty room to look through them.
    share = WRITTEN_SHARE.get(level, 0) if len(user_ids) > 1 else 0
    picked = pick_written(db, topic, user_ids, level, round(count * share))
    picked += pick_made(db, topic, user_ids, level, count - len(picked), rng)
    return sorted(picked, key=lambda question: question.difficulty)


def remember(db: Session, user_ids: list, texts: list[str]) -> None:
    """Note that these people have now seen these questions."""
    rows = [{"user_id": user_id, "mark": mark_of(text)} for user_id in user_ids for text in texts]
    if rows:
        db.execute(insert(SeenQuestion).values(rows).on_conflict_do_nothing(index_elements=["user_id", "mark"]))


# ---------- Learning how hard questions are ----------


def chance_right(skill: float, difficulty: float) -> float:
    """How likely someone playing at this level is to get a question of this difficulty right."""
    at_your_level = math.log(RIGHT_AT_YOUR_LEVEL / (1 - RIGHT_AT_YOUR_LEVEL))
    return 1 / (1 + math.exp(-(at_your_level + STEEPNESS * (skill - difficulty))))


def skill_shown(difficulties: list[float], rights: int) -> float:
    """The level at which someone would be expected to get exactly this many of these questions right."""
    low, high = -20.0, 40.0
    for _ in range(50):
        middle = (low + high) / 2
        if sum(chance_right(middle, difficulty) for difficulty in difficulties) < rights:
            low = middle
        else:
            high = middle
    return (low + high) / 2


def lessons(difficulties: dict, answers: dict) -> dict:
    """What one player's game says about each question: above 0 means harder than we thought.

    A player is only compared with themselves. If they solve the questions around it and miss this one,
    it's harder than we thought. That way it doesn't matter what level the player really is, and
    all right or all wrong says nothing."""
    rights = sum(answers.values())
    if len(answers) < 3 or rights in (0, len(answers)):
        return {}
    skill = skill_shown([difficulties[question] for question in answers], rights)
    return {question: chance_right(skill, difficulties[question]) - right for question, right in answers.items()}


def step_size(tries: int) -> float:
    """Big steps while we know little about a question, small steps later."""
    return max(0.05, 0.6 / (1 + tries / 15))


def learn(db: Session, challenge: Challenge) -> None:
    """Move the difficulty of every bank question in a finished game a little towards what the players showed."""
    keys = {question.id: question.bank_key for question in challenge.questions if question.bank_key}
    if not keys:
        return
    rows = db.execute(
        select(BankItem.key, BankItem.difficulty, BankItem.tries).where(BankItem.key.in_(set(keys.values())))
    ).all()
    known = {key: difficulty for key, difficulty, _ in rows}
    tries = {key: count for key, _, count in rows}
    difficulties = {question: known[key] for question, key in keys.items() if key in known}

    pushes: dict[str, list[tuple[float, bool]]] = {}
    for participant in challenge.participants:
        # Passing and running out of time count as wrong. Questions nobody was there for have no answer at all.
        answers = {
            answer.question_id: answer.is_correct
            for answer in participant.answers
            if answer.question_id in difficulties
        }
        lesson = lessons(difficulties, answers)
        for question, right in answers.items():
            pushes.setdefault(keys[question], []).append((lesson.get(question, 0.0), right))

    # Always in the same order, so two games ending together never wait for each other in a circle
    for key in sorted(pushes):
        change = step_size(tries[key]) * sum(push for push, _ in pushes[key])
        moved = BankItem.difficulty + change
        db.execute(
            update(BankItem)
            .where(BankItem.key == key)
            .values(
                difficulty=case((moved < 1, 1.0), (moved > TOP_LEVEL, float(TOP_LEVEL)), else_=moved),
                tries=BankItem.tries + len(pushes[key]),
                rights=BankItem.rights + sum(right for _, right in pushes[key]),
            )
        )


# ---------- How long the questions take ----------


def seconds_of(question: Picked) -> int:
    """How long this question may take. Every recipe has its own times, and written questions go by their level."""
    name, _, level = question.key.partition(":")
    if name in RECIPES:
        return RECIPES[name].seconds_at(int(level))
    return seconds_for(question.difficulty, question.text)


def usual_seconds(topic: str, level: int) -> int:
    """About how long a question gets in this topic at this level, before the questions are picked."""
    only = TOPICS[topic].area if topic in TOPICS else ""
    times: dict[str, list[int]] = {}
    for recipe in RECIPES.values():
        if recipe.lowest <= level <= recipe.highest and (not only or recipe.area == only):
            times.setdefault(recipe.area, []).append(recipe.seconds_at(level))
    if not times:
        return seconds_for(level, "")
    # In mixed maths every area gets its turn, whichever has the most recipes
    averages = [sum(some) / len(some) for some in times.values()]
    return 5 * round(sum(averages) / len(averages) / 5)


def questions_from(picked: list[Picked]) -> list[Question]:
    """The rows for a challenge's questions."""
    return [
        Question(
            position=position,
            text=one.text,
            options=[],
            correct_index=None,
            answer=one.answer,
            seconds=seconds_of(one),
            bank_key=one.key,
            drawing=one.drawing,
        )
        for position, one in enumerate(picked)
    ]
