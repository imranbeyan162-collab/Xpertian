# api/app/recipes/base.py
"""What every recipe needs: the list they join, and a few maths helpers."""

from collections.abc import Callable
from dataclasses import dataclass
from fractions import Fraction
from math import gcd
from random import Random

from app.clock import LONGEST, SHORTEST

TOP_LEVEL = 10
# A recipe that never finds fitting numbers has a mistake in it. It stops here instead of freezing the server.
MAX_DRAWS = 100_000
AREAS = ("Numbers", "Algebra", "Geometry", "Counting", "Chance")


@dataclass(frozen=True)
class Recipe:
    key: str
    area: str
    lowest: int
    highest: int
    # How long a question gets at each level from lowest to highest, with reading and working it out on paper
    seconds: tuple[int, ...]
    build: Callable[[Random, int], tuple[str, int | Fraction]]

    def seconds_at(self, level: int) -> int:
        """The time at this level. Levels outside its range use its nearest one."""
        return self.seconds[min(max(level, self.lowest), self.highest) - self.lowest]


@dataclass(frozen=True)
class Made:
    """One finished question with its exact answer."""

    text: str
    answer: Fraction


RECIPES: dict[str, Recipe] = {}


def recipe(key: str, area: str, lowest: int, highest: int, seconds: tuple[int, ...]):
    """Add a recipe to the list."""

    def add(build):
        if key in RECIPES or area not in AREAS or not 1 <= lowest <= highest <= TOP_LEVEL:
            raise ValueError(f"The recipe {key} is set up wrong.")
        if len(seconds) != highest - lowest + 1 or not all(SHORTEST <= time <= LONGEST for time in seconds):
            raise ValueError(f"The recipe {key} needs one time for each of its levels, from {SHORTEST} to {LONGEST} seconds.")
        RECIPES[key] = Recipe(key, area, lowest, highest, seconds, build)
        return build

    return add


def redraw(build):
    """For recipes where some numbers don't fit together, like a triangle that can't exist.
    The recipe returns nothing then, and we draw again."""

    def until_it_fits(rng, step):
        for _ in range(MAX_DRAWS):
            drawn = build(rng, step)
            if drawn is not None:
                return drawn
        raise RuntimeError(f"{build.__name__} found no numbers that fit.")

    return until_it_fits


def make(key: str, level: int, rng: Random) -> Made:
    """Make one question with this recipe. Levels outside its range use its nearest one."""
    chosen = RECIPES[key]
    step = min(max(level, chosen.lowest), chosen.highest) - chosen.lowest
    text, answer = chosen.build(rng, step)
    # 0 and 1 are what people type when they guess, so mostly pick a version with another answer
    for _ in range(3):
        if answer not in (0, 1):
            break
        text, answer = chosen.build(rng, step)
    return Made(text, Fraction(answer))


# ---------- Writing maths ----------


def frac(top: int, bottom: int) -> str:
    return rf"\frac{{{top}}}{{{bottom}}}"


def poly(coefficients: list[int], letter: str = "x") -> str:
    """[1, -3, 2] becomes x^2 - 3x + 2"""
    parts = []
    highest = len(coefficients) - 1
    for index, number in enumerate(coefficients):
        power = highest - index
        if number == 0:
            continue
        size = "" if abs(number) == 1 and power > 0 else str(abs(number))
        term = size + ("" if power == 0 else letter if power == 1 else f"{letter}^{{{power}}}")
        if parts:
            parts.append(f"{'-' if number < 0 else '+'} {term}")
        else:
            parts.append(f"-{term}" if number < 0 else term)
    return " ".join(parts) or "0"


def listed(items: list) -> str:
    """[3, 5, 8] becomes "$3$, $5$ and $8$" """
    words = [f"${item}$" for item in items]
    return f"{', '.join(words[:-1])} and {words[-1]}"


# ---------- Small maths tools ----------


def factors(number: int) -> dict[int, int]:
    """360 becomes {2: 3, 3: 2, 5: 1}"""
    found: dict[int, int] = {}
    divisor = 2
    while divisor * divisor <= number:
        while number % divisor == 0:
            found[divisor] = found.get(divisor, 0) + 1
            number //= divisor
        divisor += 1
    if number > 1:
        found[number] = found.get(number, 0) + 1
    return found


def count_divisors(number: int) -> int:
    total = 1
    for power in factors(number).values():
        total *= power + 1
    return total


def totient(number: int) -> int:
    """How many whole numbers up to this one share no factor with it."""
    result = number
    for prime in factors(number):
        result -= result // prime
    return result


def rich_number(rng: Random, low: int, high: int, divisors: int) -> int:
    """A number in this range with at least this many divisors, so the question isn't dull."""
    while True:
        number = rng.randint(low, high)
        if count_divisors(number) >= divisors:
            return number


def proper_fraction(rng: Random, largest: int) -> Fraction:
    """A fraction between 0 and 1, like 3/8"""
    bottom = rng.randint(2, largest)
    return Fraction(rng.randint(1, bottom - 1), bottom)


def coprime_pair(rng: Random, low: int, high: int) -> tuple[int, int]:
    """Two different numbers with no common factor."""
    while True:
        first, second = rng.randint(low, high), rng.randint(low, high)
        if first != second and gcd(first, second) == 1:
            return first, second


def _right_triangles(longest: int) -> list[tuple[int, int, int]]:
    """Right triangles with whole-number sides, like 3, 4, 5"""
    found = []
    for m in range(2, 40):
        for n in range(1, m):
            if (m - n) % 2 == 1 and gcd(m, n) == 1:
                short, tall = sorted((m * m - n * n, 2 * m * n))
                size = 1
                while size * (m * m + n * n) <= longest:
                    found.append((size * short, size * tall, size * (m * m + n * n)))
                    size += 1
    return found


RIGHT_TRIANGLES = _right_triangles(400)
