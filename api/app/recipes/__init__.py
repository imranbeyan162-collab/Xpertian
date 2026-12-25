# api/app/recipes/__init__.py
"""Recipes: questions made and solved by code. Each recipe is one kind of question, like
"count the divisors", and can make thousands of versions with an answer that is worked out, never guessed.

A recipe covers a few levels, from 1 (easiest) to 10. Write one like this:

    @recipe("divisors", "Numbers", 4, 6, seconds=(100, 110, 140))
    def divisors(rng, step):
        ...
        return "How many divisors does $360$ have?", 24

step is 0 at the recipe's lowest level and goes up by one per level. Maths goes between $ signs.

Every question can be done with pen and paper, without a calculator. make() keeps drawing until the answer is nice (see
is_nice), so choose numbers that work out most of the time, and keep the numbers in the question short as well.

seconds is how long a question gets at each of its levels. Think of a good student who writes on paper: one step
in your head is 50 to 60 seconds, two steps or a multiplication on paper 70 to 110, several steps 2 to 3 minutes,
and the hardest ones up to 5."""

from app.recipes import easy, geometry_easy, geometry_hard, hard, middle  # noqa: F401  (importing them adds their recipes to the list)
from app.recipes.base import AREAS, RECIPES, TOP_LEVEL, Made, Recipe, make

__all__ = ["AREAS", "RECIPES", "TOP_LEVEL", "Made", "Recipe", "make"]
