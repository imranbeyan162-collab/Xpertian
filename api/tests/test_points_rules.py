# api/tests/test_points_rules.py
"""The points rule on its own, with no database."""

import json
from pathlib import Path

import pytest

from app.points import DAILY_PAIR_LIMIT, busiest_pair, decide, points_by_place, shared_points

# The website draws the same table, and its tests read this same file
TABLE = json.loads((Path(__file__).parents[2] / "shared" / "points-table.json").read_text(encoding="utf-8"))


def check(source="bank", field="math", fields=("math", "math"), scores=(0, 0), pair=0, level=0):
    return decide(source, field, list(fields), list(scores), pair, level)[0]


def test_the_table_matches_the_shared_file():
    assert {str(players): points_by_place(players) for players in range(2, 11)} == TABLE


def test_a_tie_shares_the_points():
    assert shared_points(["a", "a"]) == [0, 0]
    assert shared_points(["a", "b", "b", "c"]) == [20, 0, 0, -20]


def test_a_fair_challenge_gives_points():
    assert check()
    # Harder questions than your level are fine
    assert check(level=9) and check(level=5, scores=(2000, 2100))


@pytest.mark.parametrize(
    "unfair",
    [
        {"source": "photo"},
        {"field": ""},
        {"field": "software", "fields": ("software", "software")},
        {"source": "topic"},
        {"level": 4, "scores": (2000, 2100)},
        {"fields": ("math",), "scores": (0,)},
        {"fields": ("math",) * 11, "scores": (0,) * 11},
        {"fields": ("math", "science")},
        {"scores": (0, 201)},
        {"pair": DAILY_PAIR_LIMIT},
    ],
    ids=["photo", "no field", "closed field", "own topic", "too easy", "alone", "crowd", "mixed fields", "far apart", "too often"],
)
def test_these_are_just_for_fun(unfair):
    assert not check(**unfair)


def test_the_busiest_pair_is_found():
    entries = [(1, "maya"), (1, "omar"), (2, "maya"), (2, "omar"), (2, "lina"), (3, "lina")]
    assert busiest_pair(entries, ["maya", "omar", "lina"]) == 2


@pytest.mark.xfail(reason="Known hole. Chunk 3 replaces points with a rating that fake accounts can't feed.")
def test_beating_your_own_fake_accounts_creates_no_points():
    """Nine new accounts at 0 lose on purpose. They have nothing to lose, so the points come from nowhere."""
    before = [0] * 10
    after = [max(0, points + change) for points, change in zip(before, shared_points(list(range(10))))]
    assert sum(after) == sum(before)
