# api/app/recipes/drawings_easy.py
"""The drawings for the geometry recipes that start at level 1. Each function gets the real sizes and the labels to write,
and draws the shape a little wrong on purpose, see drawing.py. When no good drawing exists it gives nothing back,
and the recipe draws other numbers."""

from math import atan2, cos, degrees, radians, sin, tan

from app.recipes.drawing import WIDTH, Sketch, Spot, between, on_circle, rough_angles, rough_ratio


def cm(size) -> str:
    return f"{size} cm"


def deg(size) -> str:
    return f"{size}°"


def _corners(left: float, right: float) -> tuple[Spot, Spot, Spot]:
    """A triangle standing on a side of length 1, with these angles at the left and the right end of it."""
    one, two = 1 / tan(radians(left)), 1 / tan(radians(right))
    return (0, 0), (1, 0), (one / (one + two), 1 / (one + two))


# ---------- Angles ----------


def triangle(left: int, right: int) -> dict | None:
    """Two angles are known, and the one at the top is asked."""
    drawn = rough_angles([left, right, 180 - left - right], asked=2)
    if drawn is None:
        return None
    a, b, c = _corners(*drawn[:2])
    sketch = Sketch(turned=c[1] > 0.9)
    sketch.shape([a, b, c])
    sketch.angle(a, b, c, deg(left))
    sketch.angle(b, c, a, deg(right))
    sketch.angle(c, a, b, "?")
    return sketch.finish("A triangle")


def angles_side_by_side(real: list[int], labels: list[str], asked: int | None = None) -> dict | None:
    """Angles around one point, on a straight line or all the way around."""
    drawn = rough_angles(real, asked)
    if drawn is None:
        return None
    whole = sum(real) == 360
    at, sketch = (0.0, 0.0), Sketch()
    turned = 12.0 if whole else 0.0
    ends = [on_circle(at, 1, turned)]
    for size in drawn:
        turned += size
        ends.append(on_circle(at, 1, turned))
    for end in ends[:-1] if whole else ends:
        sketch.line(at, end)
    for one, two, label in zip(ends, ends[1:], labels):
        sketch.angle(at, one, two, label)
    sketch.dot(at)
    return sketch.finish("Lines that meet at one point" if whole else "A straight line, and other lines that start at one point of it")


def many_sides(known: list[int], last: int) -> dict | None:
    """A shape with four or five sides. Every angle is known, except the last one."""
    drawn = rough_angles([*known, last], asked=len(known))
    if drawn is None:
        return None
    # Walk around it. The sides that are most alike and still end where they started:
    turned, ways = 0.0, []
    for size in drawn:
        ways.append((cos(radians(turned)), sin(radians(turned))))
        turned += 180 - size
    xx, xy, yy = (sum(way[i] * way[j] for way in ways) for i, j in ((0, 0), (0, 1), (1, 1)))
    x, y = sum(way[0] for way in ways), sum(way[1] for way in ways)
    flat = xx * yy - xy * xy
    p, q = (yy * x - xy * y) / flat, (xx * y - xy * x) / flat
    sides = [1 - p * way[0] - q * way[1] for way in ways]
    if min(sides) < 0.45:
        return None
    # The corner between one side and the next has the next angle of the list. The last side ends at the first corner.
    corners: list[Spot] = [(0, 0)]
    for side, way in zip(sides[:-1], ways):
        corners.append((corners[-1][0] + side * way[0], corners[-1][1] + side * way[1]))
    corners = corners[1:] + corners[:1]
    sketch = Sketch()
    sketch.shape(corners)
    labels = [deg(size) for size in known] + ["?"]
    # drawn[0] is where the first side meets the second one, and so on
    for place, label in enumerate(labels):
        sketch.angle(corners[place], corners[(place + 1) % len(corners)], corners[place - 1], label, 16)
    return sketch.finish(f"A shape with {'four' if len(corners) == 4 else 'five'} sides")


def _two_equal_sides(top: float, marks: bool = True) -> tuple[Sketch, Spot, Spot, Spot]:
    """A thin one lies down, so there's room to write in it. No marks when there's a point on AC: a mark next to it
    would seem to be about only a part of that side."""
    b, c, a = _corners(90 - top / 2, 90 - top / 2)
    sketch = Sketch(turned=top < 70)
    sketch.shape([b, c, a])
    if marks:
        sketch.equal(a, b)
        sketch.equal(a, c)
    middle = between(between(b, c), a, 0.4)
    for spot, letter in ((a, "A"), (b, "B")):
        sketch.name(spot, letter, middle)
    return sketch, a, b, c


def _rough_top(real: float) -> float:
    """The angle between the two equal sides: at least 8 degrees wrong, so the two other angles are 4 degrees wrong."""
    fitting = [top for top in range(28, 117, 4) if abs(top - real) >= 8 and (real == 90 or (top < 90) == (real < 90)) and top not in (88, 92)]
    return min(fitting, key=lambda top: abs(top - real))


def equal_sides(top: float, given: str, label: str, asked: str) -> dict | None:
    """Triangle ABC with AB = AC. given and asked say which angle: A, B or D, the one outside at C."""
    sketch, a, b, c = _two_equal_sides(_rough_top(top))
    d = (c[0] + 0.55, 0.0)
    labels = {given: label, asked: "?"}
    if "D" in labels:
        sketch.line(c, d)
        sketch.name(d, "D", (d[0], 1))
        sketch.name(c, "C", (c[0], 1))
    else:
        sketch.name(c, "C", between(between(b, c), a, 0.4))
    for name, text in labels.items():
        at, one, two = {"A": (a, b, c), "B": (b, c, a), "D": (c, d, a)}[name]
        sketch.angle(at, one, two, text)
    return sketch.finish("Triangle ABC, with marks that show that AB and AC are equally long")


def equal_sides_halved(low: int) -> dict | None:
    """The angle at A is known. The line that cuts the angle at B in half meets AC at D."""
    drawn = _rough_top(180 - 2 * low)
    sketch, a, b, c = _two_equal_sides(drawn, marks=False)
    half = radians((90 - drawn / 2) / 2)
    # Where the line from B at half the angle meets AC
    height = a[1]
    x = height / (tan(half) + height / 0.5 * 1) * 2
    d = (x, x * tan(half))
    sketch.line(b, d)
    sketch.name(c, "C", between(between(b, c), a, 0.4))
    sketch.name(d, "D", b)
    sketch.angle(a, b, c, deg(180 - 2 * low))
    sketch.angle(d, b, c, "?", 16)
    return sketch.finish("Triangle ABC, with a line from B to D on the side AC")


def equal_sides_inside(low: int, given: str, label: str) -> dict | None:
    """D lies on AC so that BD is as long as BC. The angles at A and ABD: one is known, the other one is asked."""
    drawn = min((size for size in (71, 75, 79) if abs(size - low) >= 4), key=lambda size: abs(size - low))
    sketch, a, b, c = _two_equal_sides(180 - 2 * drawn, marks=False)
    # BC is 1 long, and so is BD
    d = on_circle(b, 1, 180 - 2 * drawn)
    sketch.line(b, d)
    sketch.equal(b, c, 2)
    sketch.equal(b, d, 2)
    sketch.name(c, "C", between(between(b, c), a, 0.4))
    sketch.name(d, "D", b)
    sketch.angle(a, b, c, label if given == "A" else "?", 26)
    sketch.angle(b, d, a, "?" if given == "A" else label, 30)
    return sketch.finish("Triangle ABC, with a line from B to D on the side AC, and marks that show that BC and BD are equally long")


def crossed_lines(size: int, label: str, other: str, same_side: bool = True) -> dict | None:
    """Two parallel lines and a third one across them. The first angle is at the upper line, on the right."""
    drawn = rough_angles([size, 180 - size], asked=1)
    if drawn is None:
        return None
    lean = 1 / tan(radians(drawn[0]))
    above, below = (0.0, 1.0), (lean, 0.0)
    past = lambda share: between(above, below, share)  # noqa: E731
    left, right = min(0, lean) - 0.75, max(0, lean) + 0.75
    sketch = Sketch()
    for height in (1.0, 0.0):
        sketch.line((left, height), (right, height))
        sketch.parallel((left, height), (right, height))
    sketch.line(past(-0.2), past(1.2))
    sketch.angle(above, below, (right, 1.0), label)
    if same_side:
        sketch.angle(below, (right, 0.0), above, other)
    else:
        sketch.angle(below, above, (left, 0.0), other)
    return sketch.finish("Two parallel lines, and a third line that crosses both")


def between_parallels(up: int, down: int) -> dict | None:
    """A and C on two parallel lines, with E between the lines. The angle at E is asked."""
    drawn = rough_angles([up, down, 180 - up - down])
    if drawn is None:
        return None
    a, c, e = (-0.5 / tan(radians(drawn[0])), 1.0), (-0.5 / tan(radians(drawn[1])), 0.0), (0.0, 0.5)
    b, d = (0.55, 1.0), (0.55, 0.0)
    sketch = Sketch()
    for one, two in ((a, b), (c, d)):
        sketch.line(one, two)
        sketch.dot(one)
    sketch.line(a, e)
    sketch.line(c, e)
    for spot, letter, away in ((a, "A", (a[0] + 1, 1)), (b, "B", a), (c, "C", (c[0] + 1, 0)), (d, "D", c), (e, "E", (-1, 0.5))):
        sketch.name(spot, letter, away)
    sketch.angle(a, e, b, deg(up))
    sketch.angle(c, d, e, deg(down))
    sketch.angle(e, a, c, "?", 16)
    return sketch.finish("Two parallel lines AB and CD, and a point E between them with lines to A and C")


# ---------- Lengths ----------


def rectangle(long: int, high: int, long_label: str, high_label: str = "", square: bool = False) -> dict | None:
    """With square, an empty square stands next to it."""
    high_drawn = rough_ratio(high, long)
    sketch = Sketch()
    corners = [(0, 0), (1, 0), (1, high_drawn), (0, high_drawn)]
    sketch.shape(corners)
    sketch.size(corners[0], corners[1], long_label, corners[2])
    if high_label:
        sketch.size(corners[0], corners[3], high_label, corners[2])
    if square:
        side = (1 + high_drawn) / 2 * 0.9
        sketch.shape([(1.3, 0), (1.3 + side, 0), (1.3 + side, side), (1.3, side)])
        return sketch.finish("A rectangle, and a square next to it")
    return sketch.finish("A rectangle")


def _height(sketch: Sketch, top: Spot, foot: Spot, along: Spot, label: str) -> None:
    """A dashed line that stands on a side, with its length next to it."""
    sketch.line(top, foot, "dashed")
    sketch.right_angle(foot, along, top)
    # A little below the middle, where a triangle is wider
    sketch.size(top, foot, label, (2 * foot[0] - along[0], top[1]), 0.6)


def triangle_with_height(base: int, high: int, high_label: str) -> dict | None:
    top = (0.36, rough_ratio(high, base, most=0.84))
    sketch = Sketch()
    sketch.shape([(0, 0), (1, 0), top])
    sketch.size((0, 0), (1, 0), cm(base), top)
    _height(sketch, top, (0.36, 0), (1, 0), high_label)
    return sketch.finish("A triangle with its height")


def right_triangle_with_height(a: int, b: int, c: int) -> dict | None:
    """It lies on its longest side, and the height onto that side is asked."""
    left = degrees(atan2(b, a))
    drawn = rough_angles([left, 90 - left, 90])
    if drawn is None:
        return None
    one, two, top = _corners(*drawn[:2])
    sketch = Sketch()
    sketch.shape([one, two, top])
    sketch.right_angle(top, one, two)
    sketch.size(one, two, cm(c), top)
    sketch.size(one, top, cm(a), two)
    sketch.size(two, top, cm(b), one)
    # The label goes where there's more room
    _height(sketch, top, (top[0], 0), two if top[0] < 0.5 else one, "?")
    return sketch.finish("A right triangle that lies on its longest side, with the height onto that side")


def parallelogram(a: int, b: int, high: int) -> dict | None:
    top = rough_ratio(high, a, most=0.7)
    lean = 0.3
    sketch = Sketch()
    sketch.shape([(0, 0), (1, 0), (1 + lean, top), (lean, top)])
    sketch.size((0, 0), (1, 0), cm(a), (0.5, 1))
    sketch.size((1, 0), (1 + lean, top), cm(b), (0, top))
    _height(sketch, (lean, top), (lean, 0), (1, 0), cm(high))
    return sketch.finish("A parallelogram with its height")


def trapezium(below: int, above: int, high: int, above_label: str) -> dict | None:
    """The parallel sides are the lower one and the upper one."""
    if above < below:
        wide, narrow = 1.0, rough_ratio(above, below, most=0.84)
    else:
        wide, narrow = rough_ratio(below, above, most=0.84), 1.0
    top = rough_ratio(high, max(above, below), most=0.58)
    start = 0.4 * (wide - narrow)
    corners = [(0, 0), (wide, 0), (start + narrow, top), (start, top)]
    sketch = Sketch()
    sketch.shape(corners)
    sketch.size(corners[0], corners[1], cm(below), (0.5, 1))
    sketch.size(corners[3], corners[2], above_label, (0.5, -1))
    # Between the two sides, wherever both of them are
    x = max(start, 0) + 0.12
    _height(sketch, (x, top), (x, 0), (x + 1, 0), cm(high))
    return sketch.finish("A trapezium with its height. The upper and the lower side are parallel")


def circle(radius: int) -> dict | None:
    sketch = Sketch()
    sketch.circle((0, 0), 1)
    sketch.dot((0, 0))
    sketch.line((0, 0), (1, 0))
    sketch.size((0, 0), (1, 0), cm(radius), (0.5, -1))
    return sketch.finish("A circle with a line from its middle to its edge")


def pond(radius: int, wide: int) -> dict | None:
    inner = 0.46 if abs(radius / (radius + wide) - 0.46) > 0.02 else 0.5
    sketch = Sketch()
    sketch.circle((0, 0), 1)
    sketch.circle((0, 0), inner)
    sketch.dot((0, 0))
    sketch.line((0, 0), (inner, 0))
    sketch.size((0, 0), (inner, 0), f"{radius} m", (inner / 2, -1), 0.2)
    sketch.line((0, inner), (0, 1))
    sketch.size((0, inner), (0, 1), f"{wide} m", (-1, 1), 0.4)
    return sketch.finish("A round pond with a path around it")


def _block(sketch: Sketch, long: int, wide: int, high: float) -> tuple[float, Spot]:
    """The edges of a box you can see, and how far its back lies up and to the right."""
    back = 0.62 * rough_ratio(wide, long, most=0.84)
    x, y = back * 0.8, back * 0.6
    sketch.line((0, high), (x, high + y))
    sketch.line((1, high), (1 + x, high + y))
    sketch.line((1, 0), (1 + x, y))
    sketch.line((x, high + y), (1 + x, high + y))
    sketch.line((1 + x, y), (1 + x, high + y))
    sketch.size((0, 0), (1, 0), cm(long), (0.5, 1))
    sketch.size((1, 0), (1 + x, y), cm(wide), (0, 1))
    return high, (x, y)


def block(long: int, wide: int, high: int) -> dict | None:
    top = rough_ratio(high, long)
    sketch = Sketch()
    sketch.shape([(0, 0), (1, 0), (1, top), (0, top)])
    _block(sketch, long, wide, top)
    sketch.size((0, 0), (0, top), cm(high), (1, 0))
    return sketch.finish("A box")


def tank(long: int, wide: int, deep: float) -> dict | None:
    """How deep the water is, is asked, so it's drawn at almost the same height every time."""
    top, water = 0.6, 0.36 if abs(deep / long - 0.36) > 0.03 else 0.42
    sketch = Sketch()
    sketch.fill([(0, 0), (1, 0), (1, water), (0, water)])
    sketch.shape([(0, 0), (1, 0), (1, water), (0, water)])
    sketch.line((0, water), (0, top))
    sketch.line((1, water), (1, top))
    sketch.line((0, top), (1, top))
    _, (x, y) = _block(sketch, long, wide, top)
    sketch.fill([(1, 0), (1 + x, y), (1 + x, water + y), (1, water)])
    sketch.line((1, water), (1 + x, water + y))
    sketch.size((0, 0), (0, water), "?", (1, 0))
    return sketch.finish("A tank with water in it")


# ---------- Points that move ----------


def moved(start: str, right: int, down: int) -> dict | None:
    fall = rough_ratio(down, right, most=0.58)
    sketch = Sketch()
    sketch.arrow((0, 0), (1, 0))
    sketch.arrow((1, 0), (1, -fall))
    sketch.dot((0, 0))
    sketch.dot((1, -fall))
    sketch.name((0, 0), start, (0, 1))
    sketch.size((0, 0), (1, 0), str(right), (0.5, -1))
    sketch.size((1, 0), (1, -fall), str(down), (0, 0))
    sketch.name((1, -fall), "(?, ?)", (1, 0))
    return sketch.finish("A point that moves to the right and then down")


def mirrored(start: str, mirror: str, standing: bool, side: int) -> dict | None:
    """side is 1 when the point is on the right of the mirror, or above it, and -1 on the other side."""
    turn = (lambda x, y: (x, y)) if standing else (lambda x, y: (y, x * 0.55))
    far = WIDTH / 2
    sketch = Sketch()
    one, two = turn(0, far * 0.38), turn(0, -far * 0.38)
    if not standing:
        one, two = turn(0, far * 0.6), turn(0, -far * 0.6)
    sketch.line(one, two, "dashed")
    sketch.name(one, mirror, two)
    for spot, label in ((turn(side * 70, 0), start), (turn(-side * 70, 0), "(?, ?)")):
        sketch.dot(spot)
        sketch.name(spot, label, turn(0, 0))
    return sketch.finish("A point and its mirror image on the two sides of a dashed line")


def quarter_turn(start: str, middle: str, across: int, up: int) -> dict | None:
    """across and up say where the point is, seen from the point it turns around."""
    real = degrees(atan2(up, across)) % 360
    corner = 90 * (real // 90)
    # Straight to one side stays straight. Anything between gets one of two slanted ways.
    drawn = real if real % 90 == 0 else min((corner + 30, corner + 60), key=lambda way: abs(way - real) if abs(way - real) >= 4 else 99)
    sketch, at = Sketch(), (0.0, 0.0)
    one, two = on_circle(at, 1, drawn), on_circle(at, 1, drawn + 90)
    sketch.line(at, one)
    sketch.line(at, two)
    sketch.right_angle(at, one, two)
    way = [on_circle(at, 0.8, drawn + 8 + 74 * step / 8) for step in range(9)]
    for first, second in zip(way[:-2], way[1:-1]):
        sketch.line(first, second, "thin")
    sketch.arrow(way[-2], way[-1], "thin")
    for spot in (at, one, two):
        sketch.dot(spot)
    sketch.name(at, middle, between(one, two))
    sketch.name(one, start, at)
    sketch.name(two, "(?, ?)", at)
    return sketch.finish("A point that makes a quarter turn around another point")
