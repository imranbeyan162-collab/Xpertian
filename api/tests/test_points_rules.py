# api/tests/test_points_rules.py
"""The points rule on its own, with no database."""

import json
from pathlib import Path

import pytest

from app.points import DAILY_PAIR_LIMIT, MOST_APART, busiest_pair, decide, points_by_place, shared_places, worth

# The website draws the same table, and its tests read this same file
TABLE = json.loads((Path(__file__).parents[2] / "shared" / "points-table.json").read_text(encoding="utf-8"))


def check(source="bank", topic="geometry", fields=("math", "math"), scores=(0, 0), pair=0):
    return decide(source, topic, list(fields), list(scores), pair)[0]


def changes(tie_keys: list, scores: list[int]) -> list[int]:
    return [worth(share, points) for share, points in zip(shared_places(tie_keys), scores)]


def test_the_table_matches_the_shared_file():
    assert TABLE == {
        str(points): {str(players): points_by_place(players, points) for players in range(2, 11)} for points in (0, 1000, 2000)
    }


@pytest.mark.parametrize(
    ("points", "win", "loss"),
    [(0, 100, 0), (999, 100, 0), (1000, 50, -25), (1999, 50, -25), (2000, 25, -25), (9000, 25, -25)],
)
def test_you_climb_fast_at_first_and_slowly_later(points, win, loss):
    assert points_by_place(2, points) == [win, loss]


def test_your_own_points_decide_what_a_game_is_worth_to_you():
    assert changes(["winner", "loser"], [900, 1100]) == [100, -25]
    assert changes(["winner", "loser"], [1100, 900]) == [50, 0]


def test_from_2000_what_you_win_comes_from_the_others():
    for players in range(2, 11):
        assert sum(points_by_place(players, 2000)) == 0


def test_a_tie_shares_the_places():
    assert changes(["a", "a"], [2000, 2000]) == [0, 0]
    assert changes(["a", "b", "b", "c"], [2000] * 4) == [50, 0, 0, -50]
    assert changes(["a", "a", "b"], [0] * 3) == [75, 75, 0]


def test_a_fair_challenge_gives_points():
    assert check() and check(topic="math")
    assert check(scores=(2000, 2000 + MOST_APART))


@pytest.mark.parametrize(
    "unfair",
    [
        {"topic": ""},
        {"topic": "software", "fields": ("software", "software")},
        {"source": "topic"},
        {"fields": ("math",), "scores": (0,)},
        {"fields": ("math",) * 11, "scores": (0,) * 11},
        {"fields": ("math", "science")},
        {"scores": (1000, 2000)},
        {"scores": (0, MOST_APART + 1)},
        {"pair": DAILY_PAIR_LIMIT},
    ],
    ids=["no topic", "closed topic", "own topic", "alone", "crowd", "mixed fields", "1000 and 2000", "just too far", "too often"],
)
def test_these_are_just_for_fun(unfair):
    assert not check(**unfair)


def test_the_busiest_pair_is_found():
    entries = [(1, "maya"), (1, "omar"), (2, "maya"), (2, "omar"), (2, "lina"), (3, "lina")]
    assert busiest_pair(entries, ["maya", "omar", "lina"]) == 2


@pytest.mark.xfail(reason="Known hole until the fair play step: new accounts have nothing to lose, so someone can make fake ones to climb on.")
def test_beating_your_own_fake_accounts_creates_no_points():
    assert sum(changes(list(range(10)), [0] * 10)) == 0
