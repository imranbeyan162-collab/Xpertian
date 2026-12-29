# api/tests/test_drawings.py
"""The drawings that go with questions: clear, never exact, and never saying more than the question does."""

import re
from math import isclose
from random import Random

import pytest

from app import clock
from app.database import SessionLocal
from app.models import Challenge
from app.recipes import RECIPES, make
from app.recipes.drawing import KINDS, OFF_BY, TALLEST, WIDTH, Sketch, _is_crowded, drawn_angle, rough_angles, rough_ratio

# The kinds with a drawing, and the levels at which there's nothing to draw
WITHOUT = {"triangle_angles": {2}, "rectangle": {2}, "side_and_perimeter": {3}, "polygon_angles": {3, 4}, "circle_size": {2}}
KEYS = [
    "triangle_angles", "rectangle", "angles_at_a_point", "side_and_perimeter", "triangle_height", "slanted_shapes",
    "polygon_angles", "circle_size", "block_and_tank", "moving_points", "equal_sides", "parallel_lines",
]  # fmt: skip
DRAWN = [
    (key, level)
    for key in KEYS
    for level in range(RECIPES[key].lowest, RECIPES[key].highest + 1)
    if level not in WITHOUT.get(key, ())
]
UNKNOWN = ("?", "(?, ?)")


def some(key: str, level: int, count: int = 60):
    """Questions of this kind, the same ones every time."""
    rng = Random(f"{key} {level} drawing")
    return [make(key, level, rng) for _ in range(count)]


def plain(text: str) -> str:
    """The question without the signs for maths."""
    return text.replace(r"^\circ", "°").replace("$", "")


def labels(drawing: dict) -> list[str]:
    return [part["text"] for part in drawing["parts"] if part["kind"] == "label"]


def angles(drawing: dict) -> list[tuple[float, str]]:
    """How many degrees every angle is drawn, with what's written in it."""
    parts = drawing["parts"]
    return [(drawn_angle(part), after["text"]) for part, after in zip(parts, parts[1:]) if part["kind"] == "arc"]


# ---------- Every kind of question ----------


@pytest.mark.parametrize("key", RECIPES)
def test_which_questions_have_a_drawing(key):
    for level in range(RECIPES[key].lowest, RECIPES[key].highest + 1):
        assert all((made.drawing is not None) == ((key, level) in DRAWN) for made in some(key, level, 10))


@pytest.mark.parametrize(("key", "level"), DRAWN)
def test_a_drawing_only_shows_what_the_question_says(key, level):
    for made in some(key, level):
        written, text = labels(made.drawing), plain(made.text)
        assert all(label in UNKNOWN or label in text for label in written), (made.text, written)
        assert sum(label in UNKNOWN for label in written) <= 1
        # The words for people who can't see it have the same labels, and no other numbers
        about, _, listed = made.drawing["about"].partition(". Written in it: ")
        assert listed == f"{', '.join(written)}." and not re.search(r"\d", about)


@pytest.mark.parametrize(("key", "level"), DRAWN)
def test_a_drawing_is_clear_and_fits_a_phone(key, level):
    for made in some(key, level):
        drawing = made.drawing
        assert drawing["width"] == WIDTH and 50 <= drawing["height"] <= TALLEST
        assert {part["kind"] for part in drawing["parts"]} <= set(KINDS)
        assert not _is_crowded(drawing["parts"]), made.text
        for part in drawing["parts"]:
            last = {"circle": 2, "arc": 6}.get(part["kind"], len(part["at"]))
            for x, y in zip(part["at"][:last:2], part["at"][1:last:2]):
                assert 0 <= x <= WIDTH and 0 <= y <= drawing["height"], made.text


@pytest.mark.parametrize(("key", "level"), DRAWN)
def test_nobody_can_measure_an_angle(key, level):
    """Not on the screen, and not in what the server sends either."""
    if key not in ("triangle_angles", "angles_at_a_point", "polygon_angles", "equal_sides", "parallel_lines"):
        pytest.skip("it has no angles to measure")
    for made in some(key, level):
        found = angles(made.drawing)
        assert found
        for drawn, label in found:
            if label == "?":
                assert abs(drawn - float(made.answer)) >= OFF_BY - 0.5, made.text
            elif re.fullmatch(r"\d+°", label):
                real = int(label[:-1])
                if real == 90:
                    # A right angle may look like one
                    continue
                # The rest is wrong, but still sharp or wide
                assert abs(drawn - real) >= OFF_BY - 0.5 and (drawn < 90) == (real < 90), made.text
        if not any(label == "?" for _, label in found):
            # These ask for the larger or the smaller one of two angles with x in them
            asked = (max if "larger" in made.text else min)(drawn for drawn, _ in found)
            assert abs(asked - float(made.answer)) >= OFF_BY - 0.5, made.text


def test_nobody_can_measure_a_length():
    for made in some("side_and_perimeter", 1, 200):
        x = next(part["at"] for part in made.drawing["parts"] if part["kind"] == "shape")
        known = int(re.search(r"one of its sides is \$(\d+)", made.text)[1])
        measured = known * (x[1] - x[7]) / (x[2] - x[0])
        assert not isclose(measured, float(made.answer), rel_tol=0.05), made.text
    for made in some("block_and_tank", 3, 200):
        x = next(part["at"] for part in made.drawing["parts"] if part["kind"] == "shape")
        known = int(re.search(r"\$(\d+)\$ cm long", made.text)[1])
        assert not isclose(known * (x[1] - x[7]) / (x[2] - x[0]), float(made.answer), rel_tol=0.05), made.text


# ---------- The tools ----------


@pytest.mark.parametrize("real", [[60, 60, 60], [90, 45, 45], [15, 15, 150], [100, 117, 53, 90], [140, 60, 62, 138, 140]])
def test_rough_angles_add_up_and_are_all_wrong(real):
    drawn = rough_angles(real, asked=len(real) - 1)
    assert sum(drawn) == sum(real)
    for number, (one, other) in enumerate(zip(real, drawn)):
        assert abs(one - other) >= OFF_BY or (one == 90 and other == 90 and number < len(real) - 1)


def test_angles_that_cannot_be_drawn_well_are_not_used():
    assert rough_angles([5, 175]) is None


def test_an_angle_that_is_asked_never_shows_that_it_is_a_right_angle():
    assert rough_angles([50, 40, 90], asked=2)[2] != 90
    assert rough_angles([50, 90, 40], asked=2)[1] == 90


@pytest.mark.parametrize("most", [0.58, 0.7, 0.84, 1.35])
def test_rough_lengths_are_always_wrong(most):
    for high in range(2, 61):
        for wide in range(2, 61):
            ratio = rough_ratio(high, wide, most)
            assert ratio <= most and abs(ratio / (high / wide) - 1) >= 0.06


def test_a_drawing_with_a_label_on_a_line_is_not_used():
    crowded = Sketch()
    crowded.line((0, 0), (1, 0))
    crowded.line((0.5, 0), (0.5, 0.4))
    crowded.size((0, 0), (1, 0), "12 cm", (0.5, -1))
    assert crowded.finish("Two lines") is None
    clear = Sketch()
    clear.line((0, 0), (1, 0))
    clear.size((0, 0), (1, 0), "12 cm", (0.5, -1))
    assert clear.finish("A line")["about"] == "A line. Written in it: 12 cm."


# ---------- In a match ----------


def test_a_drawing_comes_with_its_question_and_not_earlier(sign_up, let_time_pass, run_out_the_clock, monkeypatch):
    maya = sign_up("maya")
    code = maya.create_challenge("geometry", count=10)
    monkeypatch.setattr(clock, "PAUSE_SECONDS", 3)
    maya.post(f"/play/{code}/start")
    # Nothing about the drawing may leave the server before the question opens
    assert "parts" not in maya.get(f"/play/{code}/game").text
    let_time_pass(code, 3)
    current = maya.game(code)["current"]
    with SessionLocal() as db:
        questions = db.query(Challenge).filter_by(join_code=code).one().questions
        stored = [question.drawing for question in questions]
    # Everyone at level 1 gets kinds that have a drawing
    assert all(stored) and current["drawing"] == stored[0]
    assert set(current["drawing"]) == {"width", "height", "about", "parts"}
    assert maya.game(code)["questions"] == []
    # Afterwards you see all of them again next to the answers
    run_out_the_clock(code)
    let_time_pass(code, 3 * len(stored))
    assert [question["drawing"] for question in maya.game(code)["questions"]] == stored


def test_questions_without_a_drawing_still_work(room, run_out_the_clock):
    code, (maya, _) = room("maya", "omar")
    maya.post(f"/play/{code}/start")
    current = maya.game(code)["current"]
    assert current["text"] and current["drawing"] is None
    run_out_the_clock(code)
    assert all(question["drawing"] is None for question in maya.game(code)["questions"])
