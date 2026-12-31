# api/app/recipes/drawings_middle.py
"""The drawings for the geometry recipes that start at levels 2 and 3. They work like the ones in drawings_easy.py:
real sizes in, a shape that is a little wrong on purpose out, or nothing when no good drawing exists."""

from collections.abc import Callable, Iterable
from itertools import product
from math import atan2, cos, degrees, hypot, log, radians, sin

from app.recipes.drawing import OFF_BY, Sketch, Spot, between, is_far_off, on_circle, rough_angles, rough_ratio
from app.recipes.drawings_easy import box_edges, cm

# How high something is for every 1 it is wide, from flat to tall
FLAT = (0.34, 0.4, 0.48, 0.58, 0.7, 0.84)
ANY = (*FLAT, 1.0, 1.18, 1.35, 1.6, 1.9)


def _first(drawings: Iterable[dict | None]) -> dict | None:
    """The first way to write the labels that is clear."""
    return next((drawing for drawing in drawings if drawing is not None), None)


def _nearest(options: tuple[float, ...], real: float, fits: Callable[[float], bool]) -> float | None:
    """The option that looks most like the real shape, out of the ones that don't give the answer away."""
    return min((option for option in options if fits(option)), key=lambda option: abs(log(option / real)), default=None)


# ---------- Shapes with the same shape ----------


def shadows(pole: int, short: int, long: int) -> dict | None:
    """A pole and a tower, each with its shadow on the ground. How tall the tower is, is asked."""
    high, tower = rough_ratio(pole, short), pole * long / short
    small = next(
        (size for size in (0.45, 0.4, 0.5) if is_far_off([(size * high, pole), (size, short), (1, long)], high, tower)), None
    )
    if small is None:
        return None
    foot, thick = small + 0.45, 0.07
    sketch = Sketch()
    for start, wide, tall, length, label, shadow in ((0, 0.04, small * high, small, f"{pole} m", short), (foot, 0.12, high, 1, "?", long)):
        end = start + length
        sketch.shape([(start - wide, 0), (start, 0), (start, tall), (start - wide, tall)])
        # The shadow lies flat on the ground. Three times the same grey makes it dark.
        for _ in range(3):
            sketch.fill([(start, 0), (end, 0), (end, -thick), (start, -thick)])
        sketch.line((start - wide - 0.03, 0), (end + 0.05, 0), "thin")
        sketch.size((start, -thick), (end, -thick), f"{shadow} m", (start, 1))
        sketch.size((start - wide, 0), (start - wide, tall), label, (start, 0))
    return sketch.finish("A pole and a taller tower, each with its shadow on the ground")


def same_shape(side: int, other: int) -> dict | None:
    """Two triangles with the same shape. One side of the small one is known, the matching side is asked."""
    larger = _nearest((1.3, 1.5, 1.7, 2.0), other / side, lambda size: is_far_off([(1, side)], size, other))
    if larger is None:
        return None
    sketch = Sketch()
    for start, size, label in ((0.0, 1.0, str(side)), (1.35, larger, "?")):
        corners = [(start, 0.0), (start + size, 0.0), (start + 0.3 * size, 0.62 * size)]
        sketch.shape(corners)
        sketch.size(*corners[:2], label, corners[2])
    return sketch.finish("A small triangle and a larger one with the same shape")


# ---------- Shapes with a right triangle inside ----------


def _rough_legs(long: int, short: int, longest: int, asked: int) -> float | None:
    """How high to draw a right triangle that is 1 wide. asked is the place of the asked side: 0, 1 or 2."""

    def fits(high: float) -> bool:
        sides = [(1, long), (high, short), (hypot(1, high), longest)]
        drawn, real = sides.pop(asked)
        return is_far_off(sides, drawn, real)

    return _nearest(FLAT, short / long, fits)


def right_triangle(sides: tuple[int, int, int], asked: int) -> dict | None:
    """sides are the two shorter sides, and then the longest one. asked is the place of the asked one."""
    if sides[0] < sides[1]:
        sides, asked = (sides[1], sides[0], sides[2]), {0: 1, 1: 0, 2: 2}[asked]
    high = _rough_legs(*sides, asked)
    if high is None:
        return None
    labels = ["?" if place == asked else str(side) for place, side in enumerate(sides)]
    corner, right, top = (0.0, 0.0), (1.0, 0.0), (0.0, high)
    sketch = Sketch()
    sketch.shape([corner, right, top])
    sketch.right_angle(corner, right, top)
    sketch.size(corner, right, labels[0], top)
    sketch.size(corner, top, labels[1], right)
    sketch.size(right, top, labels[2], corner)
    return sketch.finish("A right triangle")


def rectangle_corner_to_corner(sides: tuple[int, int, int], known: tuple[int, int], asked: int) -> dict | None:
    """sides are the two sides, and then the line between two opposite corners. known and asked are places in it."""
    if sides[0] < sides[1]:
        swap = {0: 1, 1: 0, 2: 2}
        sides, known, asked = (sides[1], sides[0], sides[2]), (swap[known[0]], swap[known[1]]), swap[asked]
    high = _rough_legs(*sides, asked)
    if high is None:
        return None
    labels = {place: cm(sides[place]) for place in known} | {asked: "?"}
    corners = [(0.0, 0.0), (1.0, 0.0), (1.0, high), (0.0, high)]
    sketch = Sketch()
    sketch.shape(corners)
    sketch.line(corners[0], corners[2])
    sketch.size(corners[0], corners[1], labels[0], corners[2])
    sketch.size(corners[0], corners[3], labels[1], corners[2])
    sketch.size(corners[0], corners[2], labels[2], corners[1])
    return sketch.finish("A rectangle with a line from one corner to the opposite corner")


def four_equal_sides(half: int, other_half: int, side: int, asks_around: bool) -> dict | None:
    """The lines between opposite corners are twice as long as half and other_half. The first one is known.
    Asked is the other one, or with asks_around the whole way around the shape."""
    lying = half >= other_half
    long, short = max(half, other_half), min(half, other_half)

    def fits(high: float) -> bool:
        edge = hypot(1, high)
        one, two = ((1, long), (high, short)) if lying else ((high, short), (1, long))
        return is_far_off([one, two], edge, side) if asks_around else is_far_off([one, (edge, side)], *two)

    high = _nearest(FLAT, short / long, fits)
    if high is None:
        return None
    known, other = cm(2 * half), cm(2 * other_half) if asks_around else "?"
    across, upright = (known, other) if lying else (other, known)

    left, right, top, low = (-1.0, 0.0), (1.0, 0.0), (0.0, high), (0.0, -high)
    sketch = Sketch()
    sketch.shape([left, low, right, top])
    sketch.line(left, right)
    sketch.line(top, low)
    for one, two in ((left, low), (low, right), (right, top), (top, left)):
        sketch.equal(one, two)
    # The lengths stand outside, next to arrows from end to end. Inside, they would seem to be about half a line.
    below, beside = -high - 0.14, -1.14
    for one, two, label, away in (((-1, below), (1, below), across, (0, 0)), ((beside, -high), (beside, high), upright, (0, 0))):
        middle = between(one, two)
        sketch.arrow(middle, one, "thin")
        sketch.arrow(middle, two, "thin")
        sketch.size(one, two, label, away)
    if not asks_around:
        sketch.size(right, top, cm(side), low, 0.36)
    return sketch.finish("A shape with four equally long sides, and the two lines between its opposite corners")


def two_equal_sides(base: int, side: int, high: int, unit: bool = True) -> dict | None:
    """The area is asked, so nobody may measure the height, even though it isn't there."""
    drawn = _nearest(ANY, high / base, lambda size: is_far_off([(1, base), (hypot(0.5, size), side)], size, high))
    if drawn is None:
        return None
    write = cm if unit else str
    left, right, top = (0.0, 0.0), (1.0, 0.0), (0.5, drawn)
    # A tall one lies down, so it can be larger
    sketch = Sketch(turned=drawn > 0.9)
    sketch.shape([left, right, top])
    sketch.size(left, right, write(base), top)
    sketch.size(left, top, write(side), right)
    sketch.size(right, top, write(side), left)
    return sketch.finish("A triangle with two equally long sides")


def even_trapezium(above: int, below: int, side: int, high: int) -> dict | None:
    """Its two slanted sides are equally long. The area is asked."""
    best, least = None, 1000.0
    for upper in (0.34, 0.42, 0.5, 0.6, 0.7, 0.8):
        for tall in (0.24, 0.3, 0.38, 0.48, 0.58):
            known = [(1, below), (upper, above), (hypot((1 - upper) / 2, tall), side)]
            change = abs(log(upper * below / above)) + abs(log(tall * below / high))
            if change < least and abs(upper * below / above - 1) >= 0.06 and is_far_off(known, tall, high):
                best, least = (upper, tall), change
    if best is None:
        return None
    upper, tall = best
    start = (1 - upper) / 2
    corners = [(0.0, 0.0), (1.0, 0.0), (start + upper, tall), (start, tall)]
    sketch = Sketch()
    sketch.shape(corners)
    sketch.size(corners[0], corners[1], cm(below), (0.5, 1))
    sketch.size(corners[3], corners[2], cm(above), (0.5, -1))
    sketch.size(corners[0], corners[3], cm(side), (0.5, 0))
    sketch.size(corners[1], corners[2], cm(side), (0.5, 0))
    return sketch.finish("A trapezium. The upper and the lower side are parallel")


def third_side(one: int, two: int) -> dict | None:
    """Two sides are known. The third one can have many lengths, so it's dashed and has no label."""
    corner, right = (0.0, 0.0), (1.0, 0.0)
    top = on_circle(corner, rough_ratio(one, two, most=0.84), 52)
    sketch = Sketch()
    sketch.line(corner, right)
    sketch.line(corner, top)
    sketch.line(top, right, "dashed")
    sketch.size(corner, right, cm(two), top)
    sketch.size(corner, top, cm(one), right)
    return sketch.finish("A triangle. Two sides have their length next to them, and the third side is dashed")


# ---------- Slices and blocks ----------


def _slice(sketch: Sketch, at: Spot, size: float, start: float, turned: float) -> tuple[Spot, Spot]:
    """A slice of a circle with its tip at this point. Gives back where its two straight edges end."""
    steps = max(2, round(turned / 6))
    curve = [on_circle(at, size, start + turned * step / steps) for step in range(steps + 1)]
    sketch.shape([at, *curve])
    return curve[0], curve[-1]


def _radius(sketch: Sketch, end: Spot, turned: float, start: float, label: str, share: float) -> None:
    """The length of the straight edge that ends here. A large slice has it inside: in the gap, it would seem to say how
    wide the gap is."""
    x, y = on_circle((0, 0), 0.5, start + turned / 2)
    sketch.size((0, 0), end, label, (x, y) if turned <= 200 else (end[0] - x, end[1] - y), share)


def pizza_slice(angle: int, tip: str, radius: str = "", edge: str = "", area: str = "") -> dict | None:
    """tip, radius, edge and area are the labels. The angle at the tip is wrong, and the rest has nothing to measure with."""
    # A right angle that's written in the question may look like one. The gap in three quarters of a pizza may not.
    drawn = [90.0] if angle == 90 and tip != "?" else rough_angles([angle, 360 - angle], asked=0 if angle == 90 else 1)
    if drawn is None:
        return None
    turned, at = drawn[0], (0.0, 0.0)
    lying, upright = -turned / 2, 90 - turned / 2

    def ways() -> Iterable[dict | None]:
        # A thin slice points to the left, and a wide one has its curved edge at the top. In between, both are tried.
        for start, share in product((lying, upright) if turned < 100 else (upright,), (0.7, 0.62, 0.55)):
            sketch = Sketch()
            one, two = _slice(sketch, at, 1, start, turned)
            sketch.angle(at, one, two, tip, 18)
            if radius:
                _radius(sketch, two, turned, start, radius, share)
            if edge:
                # On the right, where the curve doesn't come closer again. Above a wide slice there's no room.
                along = 0 if start <= 0 else start + turned * 0.12
                sketch.name(on_circle(at, 1.03, along), edge, at)
            if area:
                sketch.write(on_circle(at, share, start + turned / 2), area)
            yield sketch.finish("A slice of a round pizza")

    return _first(ways())


def slice_and_cone(radius: int, angle: float, label: str, asks_height: bool) -> dict | None:
    """The slice of paper, and next to it the cone it becomes. The cone always looks the same, so it says nothing."""
    drawn = rough_angles([angle, 360 - angle])
    if drawn is None:
        return None
    turned = drawn[0]

    def ways() -> Iterable[dict | None]:
        # With the gap on the left there's more room for a long label
        for start in (90 - turned / 2, -turned / 2):
            for share in (0.55, 0.65, 0.75, 0.45):
                sketch, at = Sketch(), (0.0, 0.0)
                one, two = _slice(sketch, at, 1, start, turned)
                sketch.angle(at, one, two, label, 14)
                _radius(sketch, two, turned, start, cm(radius), share)
                sketch.arrow((1.15, 0.2), (1.5, 0.2), "thin")
                middle, wide, high = 2.2, 0.52, 0.9 if abs(0.9 - _cone_height(angle)) > 0.05 else 0.8
                ground = [(middle + wide * cos(radians(step)), -0.35 + 0.16 * sin(radians(step))) for step in range(0, 360, 15)]
                sketch.shape(ground)
                tip = (middle, -0.35 + high)
                sketch.line((middle - wide, -0.35), tip)
                sketch.line((middle + wide, -0.35), tip)
                if asks_height:
                    sketch.line(tip, (middle, -0.35), "dashed")
                    sketch.size(tip, (middle, -0.35), "?", (middle - 1, 0), 0.62)
                yield sketch.finish("A slice of round paper, and the cone it becomes")

    return _first(ways())


def _cone_height(angle: float) -> float:
    """How high the cone really is, when the slice has a radius of 1."""
    return (1 - (angle / 360) ** 2) ** 0.5


def painted_block(long: int, wide: int, high: int) -> dict | None:
    """The painted sides are grey. One small cube shows how it's cut."""
    top = rough_ratio(high, long)
    sketch = Sketch()
    front = [(0.0, 0.0), (1.0, 0.0), (1.0, top), (0.0, top)]
    sketch.shape(front)
    x, y = box_edges(sketch, long, wide, top)
    sketch.size((0, 0), (0, top), cm(high), (1, 0))
    for side in (front, [(0, top), (1, top), (1 + x, top + y), (x, top + y)], [(1, 0), (1 + x, y), (1 + x, top + y), (1, top)]):
        sketch.fill(side)
    # The small cube at the corner in front, at the top
    size = 0.13
    back = size / hypot(x, y) * 0.75
    p, q = x * back, y * back
    for one, two in (
        ((1 - size, top), (1 - size, top - size)),
        ((1 - size, top - size), (1, top - size)),
        ((1, top - size), (1 + p, top - size + q)),
        ((1 + p, top - size + q), (1 + p, top + q)),
        ((1 + p, top + q), (1 - size + p, top + q)),
        ((1 - size + p, top + q), (1 - size, top)),
    ):
        sketch.line(one, two, "thin")
    return sketch.finish("A painted block, with one small cube marked at a corner")


# ---------- Points on a grid ----------


def _way(right: int, up: int) -> float:
    """The direction to draw instead of the real one. Straight stays straight, and the rest leans to the same side."""
    real = degrees(atan2(up, right)) % 360
    if real % 90 == 0:
        return real
    corner = 90 * (real // 90)
    return min((corner + lean for lean in (22, 38, 52, 68) if abs(corner + lean - real) >= OFF_BY), key=lambda way: abs(way - real))


def line_with_ends(right: int, up: int, start: str, end: str, inside: str = "", share: float = 0.5) -> dict | None:
    """A line between two points. right and up say how to get from the first one to the second one.
    inside is the name of a point on the line, share of the way along. Without one, the length is asked."""
    way = _way(right, up)
    one, two = (0.0, 0.0), on_circle((0, 0), 1, way)
    sketch = Sketch()
    sketch.line(one, two)
    level = abs(two[1]) < 0.01
    for spot, label, other in ((one, start, two), (two, end, one)):
        sketch.dot(spot)
        # The higher end has its label above it, and the lower one below it. On a flat line both are above.
        above = level or spot[1] > other[1]
        sketch.name(spot, label, (spot[0], spot[1] + (-1 if above else 1)))
    if not inside:
        sketch.size(one, two, "?", (0.5 * two[0] + sin(radians(way)), 0.5 * two[1] - cos(radians(way))))
        return sketch.finish("A line between two points")
    middle = between(one, two, share)
    sketch.dot(middle)
    sketch.name(middle, inside, (middle[0] + sin(radians(way)), middle[1] - cos(radians(way))))
    if share == 0.5:
        sketch.equal(one, middle)
        sketch.equal(middle, two)
    return sketch.finish("A line between two points, with another point on it")


def cut_line(right: int, up: int, start: str, end: str, inside: str, first: int, second: int) -> dict | None:
    """The point on the line is nearer to the same end as the real one, but not at the real place."""
    real = first / (first + second)
    share = min((size for size in (0.25, 0.35, 0.42, 0.58, 0.65, 0.75) if abs(size - real) >= 0.04 and (size < 0.5) == (real < 0.5)), key=lambda size: abs(size - real))
    return line_with_ends(right, up, start, end, inside, share)


def parallelogram_with_names(first: tuple[int, int], second: tuple[int, int]) -> dict | None:
    """first is the way from A to B, and second from B to C. The corners only get their letters."""
    way = _way(*first)
    real = (degrees(atan2(second[1], second[0]) - atan2(first[1], first[0])) + 180) % 360 - 180
    turn = min((size for size in (50, 65, 115, 130) if abs(size - abs(real)) >= OFF_BY), key=lambda size: abs(size - abs(real)))
    turn = turn if real > 0 else -turn
    one, two = (1, 0.62) if hypot(*first) >= hypot(*second) else (0.62, 1)
    a = (0.0, 0.0)
    b = on_circle(a, one, way)
    c = on_circle(b, two, way + turn)
    d = (c[0] - b[0], c[1] - b[1])
    middle = between(a, c)
    sketch = Sketch()
    sketch.shape([a, b, c, d])
    for spot, letter in ((a, "A"), (b, "B"), (c, "C"), (d, "D")):
        sketch.name(spot, letter, middle)
    return sketch.finish("A parallelogram with the corners A, B, C and D")

