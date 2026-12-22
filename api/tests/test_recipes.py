# tests/test_recipes.py
"""Every question made by code is solved a second way, from its text alone."""

import re
from collections import Counter
from fractions import Fraction
from math import isclose
from random import Random

import pytest

from app.numbers import read_number, write_number
from app.recipes import RECIPES, TOP_LEVEL, make
from tests import brute, brute_geometry

TIERS = [(recipe.key, level) for recipe in RECIPES.values() for level in range(recipe.lowest, recipe.highest + 1)]


def agree(answer: Fraction, second) -> bool:
    if isinstance(second, float):
        return isclose(float(answer), second, rel_tol=1e-6, abs_tol=1e-6)
    return answer == second


@pytest.mark.parametrize("key", RECIPES)
def test_every_answer_is_right(key):
    recipe = RECIPES[key]
    solve = getattr(brute_geometry, key, None) or getattr(brute, key)
    for level in range(recipe.lowest, recipe.highest + 1):
        rng = Random(f"{key} {level}")
        for _ in range(12 if key in brute.SLOW | brute_geometry.SLOW else 70):
            made = make(key, level, rng)
            second = solve(made.text)
            assert agree(made.answer, second), f"{made.text} Recipe: {made.answer}. Second way: {second}"


@pytest.mark.parametrize("key", RECIPES)
def test_questions_are_well_written(key):
    recipe = RECIPES[key]
    for level in range(recipe.lowest, recipe.highest + 1):
        rng = Random(f"{key} {level} text")
        for _ in range(60):
            made = make(key, level, rng)
            assert len(made.text) <= 500
            assert made.text.count("$") % 2 == 0 and made.text.count("{") == made.text.count("}")
            assert not re.search(r"\$\s*\$|  |\+ -|- -", made.text), made.text
            # Whatever the answer is, a player can type it
            assert read_number(write_number(made.answer)) == made.answer
            assert len(write_number(made.answer)) <= 16


@pytest.mark.parametrize("key", RECIPES)
def test_guessing_the_same_number_every_time_does_not_work(key):
    recipe = RECIPES[key]
    for level in range(recipe.lowest, recipe.highest + 1):
        rng = Random(f"{key} {level} guess")
        answers = Counter(make(key, level, rng).answer for _ in range(100))
        assert answers[0] + answers[1] <= 10
        assert answers.most_common(1)[0][1] <= 40, f"{key} at level {level}: {answers.most_common(3)}"


def test_every_level_has_enough_kinds_for_a_game():
    for level in range(1, TOP_LEVEL + 1):
        kinds = [RECIPES[key].area for key, tier_level in TIERS if tier_level == level]
        assert len(kinds) >= 20 and kinds.count("Geometry") >= 12, level


@pytest.mark.parametrize(
    ("typed", "value"),
    [
        ("12", 12), (" -3 ", -3), ("+4", 4), ("\u22125", -5), ("3/4", Fraction(3, 4)), ("6 / 8", Fraction(3, 4)),
        ("-1/2", Fraction(-1, 2)), ("1 1/2", Fraction(3, 2)), ("0.75", Fraction(3, 4)), (".5", Fraction(1, 2)),
        ("2.", 2), ("1,250", 1250), ("12,345,678", 12345678),
    ],
)  # fmt: skip
def test_people_can_type_numbers_their_own_way(typed, value):
    assert read_number(typed) == value


@pytest.mark.parametrize("typed", ["", " ", "abc", "1/0", "1 1/0", "1e9", "1e999999999", "0,5", "1,23", "--1", "1/2/3", "0x10", "9" * 41, "\u0663", "inf", "nan", "."])
def test_anything_else_is_not_a_number(typed):
    assert read_number(typed) is None
