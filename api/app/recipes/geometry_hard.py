# api/app/recipes/geometry_hard.py
"""Geometry recipes that start at levels 5 to 8. The shapes are chosen so that the answer is one short number."""

from fractions import Fraction as F
from math import atan2, gcd, isqrt

from app.recipes.base import RIGHT_TRIANGLES, coprime_pair, frac, recipe, redraw
from app.recipes.geometry_easy import MEDIUM, SMALL, deg, point


def root(value) -> F | None:
    """The square root, when it's a whole number or a fraction."""
    value = F(value)
    if value < 0:
        return None
    top, bottom = isqrt(value.numerator), isqrt(value.denominator)
    return F(top, bottom) if top * top == value.numerator and bottom * bottom == value.denominator else None


def _whole_triangles(longest: int) -> list[tuple[int, int, int, int]]:
    """Triangles with whole-number sides and a whole-number area, but no right angle: two right triangles
    side by side. (base, left side, right side, area), and the height lands inside the base."""
    found = set()
    by_leg: dict[int, list] = {}
    for a, b, c in RIGHT_TRIANGLES:
        if c <= longest:
            by_leg.setdefault(a, []).append((b, c))
            by_leg.setdefault(b, []).append((a, c))
    for height, parts in by_leg.items():
        for left, side in parts:
            for right, other in parts:
                base = left + right
                squares = sorted((base * base, side * side, other * other))
                if side < other and base <= longest and squares[0] + squares[1] != squares[2]:
                    found.add((base, side, other, height * base // 2))
    return sorted(found)


WHOLE = _whole_triangles(75)
SIDES = "The sides of triangle $ABC$ are $AB = {c}$ cm, $BC = {a}$ cm and $CA = {b}$ cm."


def whole_triangle(rng) -> tuple[int, int, int, int]:
    """Sides a, b, c in any order, and the area."""
    *sides, area = rng.choice(WHOLE)
    rng.shuffle(sides)
    return *sides, area


# ---------- Levels 5 to 8 ----------


@recipe("height_in_a_right_triangle", "Geometry", 5, 7, seconds=(120, 140, 160))
@redraw
def height_in_a_right_triangle(rng, step):
    start = "In triangle $ABC$, the angle at $C$ is a right angle. The height from $C$ meets the side $AB$ at $D$."
    if step == 0:
        m, n = rng.sample(range(1, 10), 2)
        size = rng.randint(1, 6)
        return f"{start} $AD$ is ${size * m * m}$ cm and $DB$ is ${size * n * n}$ cm. How long is $CD$, in cm?", size * m * n
    if step == 1:
        near, leg = rng.randint(2, 40), rng.randint(3, 60)
        rest = F(leg * leg, near) - near
        if rest <= 0 or 4 % rest.denominator:
            return None
        return f"{start} $AC$ is ${leg}$ cm and $AD$ is ${near}$ cm. How long is $DB$, in cm?", rest
    a, b, c = rng.choice(MEDIUM)
    a, b = rng.choice([(a, b), (b, a)])
    longest = F(c * c, a)
    return f"{start} $AC$ is ${c}$ cm and $CD$ is ${b}$ cm. How long is $AB$, in cm?", longest


@recipe("lines_in_a_trapezium", "Geometry", 5, 8, seconds=(130, 180, 180, 180))
@redraw
def lines_in_a_trapezium(rng, step):
    a, b = sorted(rng.sample(range(2, 50), 2), reverse=True)
    start = "In trapezium $ABCD$, the sides $AB$ and $CD$ are parallel, and the lines $AC$ and $BD$ cross at $P$."
    if step == 0:
        whole = rng.randint(5, 80)
        part = F(whole * a, a + b)
        if part.denominator > 20:
            return None
        return f"{start} $AB$ is ${a}$ cm, $CD$ is ${b}$ cm and $AC$ is ${whole}$ cm. How long is $AP$, in cm?", part
    if step == 1:
        m, n = rng.sample(range(1, 12), 2)
        size = rng.randint(1, 8)
        return f"{start} Triangle $ABP$ has an area of ${size * m * m}$ cm² and triangle $CDP$ has an area of ${size * n * n}$ cm². What is the area of the whole trapezium in cm²?", size * (m + n) ** 2
    if step == 2:
        return f"{start} $AB$ is ${a}$ cm and $CD$ is ${b}$ cm. A line through $P$, parallel to $AB$, runs from one side of the trapezium to the other. How long is it, in cm?", F(2 * a * b, a + b)
    x, y, z = rng.choice(SMALL)
    if rng.random() < 0.6:
        known, other = rng.choice([(x + y, y - x), (y - x, x + y)])
        return f"A line parallel to the two parallel sides of a trapezium cuts it into two pieces with equal areas. The part of the line inside the trapezium is ${z}$ cm long. One of the parallel sides is ${known}$ cm long. How long is the other one, in cm?", other
    return f"A trapezium has parallel sides of ${x + y}$ cm and ${y - x}$ cm. A line parallel to them cuts it into two pieces with equal areas. How long is the part of that line inside the trapezium, in cm?", z


@recipe("circle_in_a_triangle", "Geometry", 5, 8, seconds=(100, 200, 210, 270))
@redraw
def circle_in_a_triangle(rng, step):
    if step == 0:
        a, b, c = rng.choice(RIGHT_TRIANGLES)
        if c > 250:
            return None
        return f"A right triangle has sides of ${a}$, ${b}$ and ${c}$ cm. What is the radius of the largest circle that fits inside it, in cm?", (a + b - c) // 2
    a, b, c, area = whole_triangle(rng)
    if step == 3 and rng.random() < 0.5:
        a, b, c = rng.choice(MEDIUM)
        area = a * b // 2
    inside, outside = F(2 * area, a + b + c), F(a * b * c, 4 * area)
    sides = f"A triangle has sides of ${a}$, ${b}$ and ${c}$ cm."
    if step == 1:
        return f"{sides} What is the radius of the largest circle that fits inside it, in cm?", inside
    if step == 2:
        return f"{sides} A circle goes through its three corners. What is the radius of that circle, in cm?", outside
    between = outside * (outside - 2 * inside)
    return f"{sides} One circle goes through its three corners, and another one inside it touches all three sides. The centres of the two circles are $d$ cm apart. What is $d^2$?", between


@recipe("lines_that_touch_a_circle", "Geometry", 5, 8, seconds=(110, 110, 120, 140))
@redraw
def lines_that_touch_a_circle(rng, step):
    a, b, c = rng.choice(SMALL)
    a, b = rng.choice([(a, b), (b, a)])
    if step == 0:
        gap = c - a
        return f"A circle has a radius of ${a}$ cm. The point $P$ lies outside it, ${gap}$ cm from the nearest point of the circle. A line through $P$ touches the circle at $T$. How long is $PT$, in cm?", b
    if step == 1:
        p, q, r = (rng.randint(2, 30) for _ in range(3))
        rest = F(p * q, r)
        if rest.denominator > 10 or r in (p, q):
            return None
        return f"Two lines $AB$ and $CD$ inside a circle, with their ends on it, cross at $P$. $AP$ is ${p}$ cm, $PB$ is ${q}$ cm and $CP$ is ${r}$ cm. How long is $CD$, in cm?", r + rest
    if step == 2:
        m, n = sorted(rng.sample(range(1, 11), 2))
        size = rng.randint(1, 5)
        touching, near, far = size * m * n, size * m * m, size * n * n
        start = "From a point $P$ outside a circle, one line touches the circle at $T$. Another line meets the circle first at $A$ and then at $B$."
        if rng.random() < 0.5:
            return f"{start} $PA$ is ${near}$ cm and $AB$ is ${far - near}$ cm. How long is $PT$, in cm?", touching
        return f"{start} $PT$ is ${touching}$ cm and $PA$ is ${near}$ cm. How long is $AB$, in cm?", far - near
    small = rng.randint(1, 40)
    if rng.random() < 0.5:
        # The line touches both circles from the same side
        big = small + a
        if c <= big + small:
            return None
        return f"Two circles have radii of ${big}$ cm and ${small}$ cm, and their centres are ${c}$ cm apart. A straight line touches both circles and has them on the same side. How far apart are the two points where it touches them, in cm?", b
    if small >= a:
        return None
    return f"Two circles have radii of ${a - small}$ cm and ${small}$ cm, and their centres are ${c}$ cm apart. A straight line touches both circles and passes between them. How far apart are the two points where it touches them, in cm?", b


@recipe("cut_by_a_bisector", "Geometry", 5, 8, seconds=(110, 130, 180, 180))
@redraw
def cut_by_a_bisector(rng, step):
    a, b, c = (rng.randint(4, 40) for _ in range(3))
    if a >= b + c or b >= a + c or c >= a + b or b == c:
        return None
    start = "In triangle $ABC$, the line that cuts the angle at $A$ in half meets the side $BC$ at $D$."
    bd, dc = F(a * c, b + c), F(a * b, b + c)
    if step == 0:
        if bd.denominator > 10:
            return None
        return f"{start} $AB$ is ${c}$ cm, $AC$ is ${b}$ cm and $BC$ is ${a}$ cm. How long is $BD$, in cm?", bd
    if bd.denominator > 1:
        return None
    if step == 1:
        return f"{start} $BD$ is ${bd}$ cm, $DC$ is ${dc}$ cm and $AB$ is ${c}$ cm. What is the perimeter of the triangle in cm?", a + b + c
    if step == 2:
        return f"{start} $AB$ is ${c}$ cm, $AC$ is ${b}$ cm and $BC$ is ${a}$ cm. What is $AD^2$?", b * c - bd * dc
    return (
        "In triangle $ABC$, the lines that cut its three angles in half meet at $I$. The one from $A$ meets the side $BC$ at $D$. "
        f"$AB$ is ${c}$ cm, $AC$ is ${b}$ cm and $BC$ is ${a}$ cm. How many times as long as $ID$ is $AI$?",
        F(b + c, a),
    )


# Half the length and half the width of the ground, the height, and the edge up to the tip
TENTS = [(p, q, b, c) for p, q, half in MEDIUM for one, two, c in MEDIUM for a, b in ((one, two), (two, one)) if a == half]


@recipe("pyramids", "Geometry", 5, 8, seconds=(80, 190, 190, 190))
@redraw
def pyramids(rng, step):
    if step == 0:
        a, h = rng.randint(2, 30), rng.randint(3, 40)
        return f"A pyramid stands on a square with sides of ${a}$ cm. It is ${h}$ cm high. What is its volume in cm³?", F(a * a * h, 3)
    a, b, c = rng.choice(SMALL)
    a, b = rng.choice([(a, b), (b, a)])
    if step == 1:
        if rng.random() < 0.5:
            a, b = rng.randint(2, 25), rng.randint(3, 40)
            return f"A pyramid stands on a square with sides of ${2 * a}$ cm. Its tip is ${b}$ cm above the middle of the square. The four edges that go up to the tip are $e$ cm long. What is $e^2$?", 2 * a * a + b * b
        if rng.random() < 0.5:
            return f"A pyramid stands on a square with sides of ${2 * a}$ cm. From its tip down to the middle of a side of the square it's ${c}$ cm, and the tip is right above the middle of the square. What is its volume in cm³?", F(4 * a * a * b, 3)
        return f"A pyramid stands on a square with sides of ${2 * a}$ cm. Its tip is ${b}$ cm above the middle of the square. What is the area of all its sides together, with the square, in cm²?", 4 * a * a + 4 * a * c
    if step == 2:
        low, high, h = rng.randint(3, 30), rng.randint(1, 20), rng.randint(3, 30)
        if high >= low:
            return None
        return f"The top of a square pyramid is cut off, parallel to the ground. What's left is ${h}$ cm high. It stands on a square with sides of ${low}$ cm and has a square with sides of ${high}$ cm on top. What is its volume in cm³?", F(h * (low * low + low * high + high * high), 3)
    # Half of the line from corner to corner of the ground, the height, and the slanted edge make a right triangle
    p, q, b, c = rng.choice(TENTS)
    start = f"A pyramid stands on a rectangle of ${2 * p}$ cm by ${2 * q}$ cm. The four edges that go up to its tip are all ${c}$ cm long."
    if 4 * p * q * b > 30_000:
        return f"{start} How high is it, in cm?", b
    return f"{start} What is its volume in cm³?", F(4 * p * q * b, 3)


# Lines whose distance to any whole-number point is a fraction, like 3x + 4y = 7
TILTED = [(3, 4, 5), (4, 3, 5), (5, 12, 13), (12, 5, 13), (8, 15, 17), (15, 8, 17), (6, 8, 10), (7, 24, 25)]


def _line(a: int, b: int, end: int) -> str:
    one, two = ("" if abs(n) == 1 else abs(n) for n in (a, b))
    return f"${'-' if a < 0 else ''}{one}x {'-' if b < 0 else '+'} {two}y = {end}$"


@recipe("points_and_lines", "Geometry", 5, 8, seconds=(120, 140, 220, 170))
@redraw
def points_and_lines(rng, step):
    a, b, c = rng.choice(TILTED)
    b *= rng.choice([-1, 1])
    x, y, end = rng.randint(-15, 15), rng.randint(-15, 15), rng.randint(-60, 60)
    if step in (0, 2):
        # Choose how far the point is from the line first, so the answer is a short number
        away = rng.randint(1, 15) if step == 0 else F(c if c > 10 else rng.randint(1, 12))
        end = a * x + b * y + rng.choice([-1, 1]) * int(away) * c
        if abs(end) > 400:
            return None
    off = a * x + b * y - end
    if off == 0:
        return None
    if step == 0:
        return f"How far is the point {point(x, y)} from the line {_line(a, b, end)}?", F(abs(off), c)
    if step == 1:
        times = rng.randint(2, 4)
        other = end * times + rng.choice([-1, 1]) * rng.randint(1, 30) * c
        return f"How far apart are the parallel lines {_line(a, b, end)} and {_line(times * a, times * b, other)}?", F(abs(end * times - other), times * c)
    if step == 2:
        first = rng.random() < 0.5
        moved = F(x) - F(2 * a * off, c * c) if first else F(y) - F(2 * b * off, c * c)
        return f"The point {point(x, y)} is reflected in the line {_line(a, b, end)}. What is the {'first' if first else 'second'} coordinate of its mirror image?", moved
    away = F(abs(off), c)
    if away.denominator > 1:
        return None
    fitting = [(t[2], 2 * (t[1] if t[0] == away else t[0])) for t in RIGHT_TRIANGLES if away in t[:2] and t[2] <= 100]
    if not fitting:
        return None
    radius, inside = rng.choice(fitting)
    return f"A circle has its centre at {point(x, y)} and a radius of ${radius}$. How long is the part of the line {_line(a, b, end)} inside the circle?", inside


@recipe("circles_with_coordinates", "Geometry", 6, 8, seconds=(120, 160, 200))
@redraw
def circles_with_coordinates(rng, step):
    x, y, r = rng.randint(-12, 12), rng.randint(-12, 12), rng.randint(2, 15)
    if x == 0 or y == 0:
        return None

    def term(number: int, letter: str) -> str:
        return f"{'-' if number < 0 else '+'} {abs(number)}{letter}"

    rest = x * x + y * y - r * r
    equation = f"$x^2 + y^2 {term(-2 * x, 'x')} {term(-2 * y, 'y')}{' ' + term(rest, '') if rest else ''} = 0$"
    if step == 0:
        return f"What is the radius of the circle {equation}?", r
    if step == 1:
        u, v = rng.randint(-20, 20), rng.randint(-20, 20)
        apart = root((x - u) ** 2 + (y - v) ** 2)
        if apart is None or apart in (0, r):
            return None
        return f"How far is the point {point(u, v)} from the nearest point of the circle {equation}?", abs(apart - r)
    # Choose the answer first, so that small ones don't turn up far too often
    r, half = rng.randint(4, 20), rng.randint(2, 19)
    steps = [(p, q) for p in range(1, r) if (q := root(r * r - half * half - p * p))]
    if half >= r or not steps:
        return None
    p, q = rng.choice(steps)
    u, v = x + rng.choice([-p, p]), y + rng.choice([-int(q), int(q)])
    rest = x * x + y * y - r * r
    equation = f"$x^2 + y^2 {term(-2 * x, 'x')} {term(-2 * y, 'y')}{' ' + term(rest, '') if rest else ''} = 0$"
    return f"The point {point(u, v)} lies inside the circle {equation}. Many lines go through that point. How long is the part inside the circle for the line where that part is shortest?", 2 * half


# ---------- Levels 6 to 9 ----------


@recipe("where_a_circle_touches", "Geometry", 6, 8, seconds=(130, 150, 180))
@redraw
def where_a_circle_touches(rng, step):
    x, y, z = (rng.randint(2, 30) for _ in range(3))
    if step == 0:
        return f"{SIDES.format(a=y + z, b=x + z, c=x + y)} A circle inside the triangle touches all three sides. It touches $BC$ at $D$. How long is $BD$, in cm?", y
    if step == 1:
        r = rng.randint(2, 15)
        ab, bc, cd = (rng.randint(2 * r + 1, 4 * r + 20) for _ in range(3))
        da = ab + cd - bc
        if da <= 2 * r:
            return None
        return f"A circle with a radius of ${r}$ cm touches all four sides of $ABCD$ from the inside. $AB$ is ${ab}$ cm and $CD$ is ${cd}$ cm. What is the area of $ABCD$ in cm²?", r * (ab + cd)
    a, b, c = rng.choice(RIGHT_TRIANGLES)
    small = (a + b - c) // 2
    return f"The largest circle inside a right triangle touches the longest side and cuts it into pieces of ${a - small}$ cm and ${b - small}$ cm. What is the area of the triangle in cm²?", a * b // 2


def _sixty(longest: int) -> list[tuple[int, int, int]]:
    """Triangles with whole-number sides and an angle of 60 degrees between the first two."""
    return [(a, b, c) for a in range(1, longest) for b in range(1, longest) if a != b and (c := root(a * a - a * b + b * b)) and c.denominator == 1]


SIXTY = _sixty(80)


@recipe("two_sides_and_an_angle", "Geometry", 6, 9, seconds=(120, 180, 210, 260))
@redraw
def two_sides_and_an_angle(rng, step):
    if step == 0:
        a, b, c = rng.choice(SIXTY)
        if rng.random() < 0.5:
            return f"Two sides of a triangle are ${a}$ cm and ${b}$ cm long, and the angle between them is {deg(60)}. How long is the third side, in cm?", c
        # Next to it is a triangle with 120 degrees: sides b - a and a
        if b <= a:
            return None
        return f"Two sides of a triangle are ${a}$ cm and ${b - a}$ cm long, and the angle between them is {deg(120)}. How long is the third side, in cm?", c
    a, b, c = (rng.randint(5, 40) for _ in range(3))
    if a >= b + c or b >= a + c or c >= a + b:
        return None
    if step == 1:
        return f"{SIDES.format(a=a, b=b, c=c)} $M$ is the middle of $BC$. What is $AM^2$?", F(2 * b * b + 2 * c * c - a * a, 4)
    if step == 2:
        m = rng.randint(1, a - 1)
        answer = F(b * b * m + c * c * (a - m), a) - m * (a - m)
        if answer.denominator > 4 or 2 * m == a:
            return None
        return f"{SIDES.format(a=a, b=b, c=c)} Point $D$ lies on $BC$, ${m}$ cm from $B$. What is $AD^2$?", answer
    # Two triangles on one line across a four-sided shape: the angle at one corner gives that line, and so the other angle
    a, b, c = rng.choice(SIXTY)
    others = [t for t in SIXTY if t[2] == c and t[:2] != (a, b) and t[:2] != (b, a) and t[1] > t[0]]
    if not others:
        return None
    p, q, _ = rng.choice(others)
    return (
        f"The corners of $ABCD$ lie on a circle, in this order. Angle $ABC$ is {deg(60)}, $AB$ is ${a}$ cm, $BC$ is ${b}$ cm and $CD$ is ${p}$ cm. How long is $DA$, in cm?",
        q - p,
    )


@recipe("angles_in_a_regular_shape", "Geometry", 6, 8, seconds=(150, 190, 240))
@redraw
def angles_in_a_regular_shape(rng, step):
    n = rng.randint(7, 60 if step == 2 else 40)
    start = f"A polygon has ${n}$ equal sides and ${n}$ equal angles. Its corners are numbered from $1$ to ${n}$, going around."
    if step == 0:
        i, j, k = rng.sample(range(1, n + 1), 3)
        # Going round from i to k without passing j
        around = (k - i) % n
        if (j - i) % n < around:
            around = n - around
        return f"{start} Lines are drawn from corner ${j}$ to corner ${i}$ and to corner ${k}$. How many degrees is the angle between them?", F(180 * around, n)
    if step == 1:
        i, j, k, m = rng.sample(range(1, n + 1), 4)
        turned = F(180 * ((i + j - k - m) % n), n)
        if turned in (0, 90):
            return None
        return f"{start} One line goes through corners ${i}$ and ${j}$, and another goes through corners ${k}$ and ${m}$. How many degrees is the smaller angle between the two lines?", min(turned, 180 - turned)
    kind = rng.choice(["right", "larger", "smaller"])
    half = (n - 1) // 2
    large = n * (half * (half - 1) // 2)
    right = n // 2 * (n - 2) if n % 2 == 0 else 0
    every = n * (n - 1) * (n - 2) // 6
    if kind == "right":
        if n % 2:
            return None
        return f"{start} You pick three corners and draw a triangle. How many of these triangles have a right angle?", right
    if kind == "larger":
        return f"{start} You pick three corners and draw a triangle. How many of these triangles have an angle larger than {deg(90)}?", large
    return f"{start} You pick three corners and draw a triangle. In how many of these triangles are all angles smaller than {deg(90)}?", every - large - right


# ---------- Levels 7 to 10 ----------


# Boxes where the line from corner to corner through the inside is a whole number
BOXES = [(a, b, c, int(d)) for a in range(1, 41) for b in range(a, 41) for c in range(b, 41) if (d := root(a * a + b * b + c * c)) and d.denominator == 1]
# A corner cut off a block: the three edges, and how far the cut is from the corner
CUT_CORNERS = [
    (a, b, c, away)
    for a in range(1, 61)
    for b in range(a, 61)
    for c in range(b, 61)
    if (face := root((a * b) ** 2 + (b * c) ** 2 + (a * c) ** 2)) and (away := F(a * b * c) / face).denominator <= 12
]


@recipe("inside_a_box", "Geometry", 7, 10, seconds=(110, 140, 190, 240))
@redraw
def inside_a_box(rng, step):
    if step == 0:
        a, b, c, d = rng.choice(BOXES)
        a, b, c = rng.sample([a, b, c], 3)
        return f"A room is ${a}$ m long, ${b}$ m wide and ${c}$ m high. How far is it in a straight line through the air from one corner of the floor to the opposite corner of the ceiling, in metres?", d
    a, b, c = (rng.randint(2, 30) for _ in range(3))
    if step == 1:
        return f"All eight corners of a box of ${a}$ by ${b}$ by ${c}$ cm touch the inside of a ball. The outside of the ball has an area of $k\\pi$ cm². What is $k$?", a * a + b * b + c * c
    if step == 2:
        x, y, z = sorted((a, b, c))
        return f"An ant sits on a corner of a box of ${a}$ by ${b}$ by ${c}$ cm. It walks over the outside of the box to the opposite corner, the one farthest away. Its shortest way is $d$ cm long. What is $d^2$?", (x + y) ** 2 + z * z
    a, b, c, away = rng.choice(CUT_CORNERS)
    a, b, c = rng.sample([a, b, c], 3)
    return f"Three edges of a block meet at the corner $O$. Point $A$ lies on the first edge, ${a}$ cm from $O$. Point $B$ lies on the second, ${b}$ cm from $O$. Point $C$ lies on the third, ${c}$ cm from $O$. How far is $O$ from the flat plane through $A$, $B$ and $C$, in cm?", away


def _area_twice(corners: list[tuple[int, int]]) -> int:
    return sum(x * v - u * y for (x, y), (u, v) in zip(corners, corners[1:] + corners[:1]))


def _around(rng, count: int, size: int) -> list[tuple[int, int]] | None:
    """The corners of a shape without dents, in order."""
    points = [(rng.randint(-size, size), rng.randint(-size, size)) for _ in range(count)]
    middle = sum(x for x, _ in points) / count, sum(y for _, y in points) / count
    points.sort(key=lambda spot: atan2(spot[1] - middle[1], spot[0] - middle[0]))
    for index in range(count):
        (x, y), (u, v), (p, q) = (points[(index + k) % count] for k in range(3))
        if (u - x) * (q - v) - (v - y) * (p - u) <= 0:
            return None
    return points


@recipe("corners_on_a_grid", "Geometry", 7, 10, seconds=(170, 210, 270, 210))
@redraw
def corners_on_a_grid(rng, step):
    if step < 2:
        corners = _around(rng, 4 + step, 12)
        if corners is None:
            return None
        names = "$ABCD$" if step == 0 else "$ABCDE$"
        listed = ", ".join(point(x, y) for x, y in corners[:-1])
        return f"The corners of {names}, in order, are {listed} and {point(*corners[-1])}. What is the area of {names}?", F(_area_twice(corners), 2)
    if step == 2:
        # Points on the edges, then Pick's rule for the inside
        corners = _around(rng, 4, 15)
        if corners is None:
            return None
        edge = sum(gcd(u - x, v - y) for (x, y), (u, v) in zip(corners, corners[1:] + corners[:1]))
        listed = ", ".join(point(x, y) for x, y in corners[:-1])
        return f"The corners of a four-sided shape, in order, are {listed} and {point(*corners[-1])}. How many points with whole-number coordinates lie inside it, not on its edges?", (_area_twice(corners) - edge + 2) // 2
    a, b, c = rng.randint(1, 12), rng.randint(2, 12), rng.randint(-12, 12)
    size = rng.randint(5, 60)
    one, two = F(a * c + 2 * size, b), F(a * c - 2 * size, b)
    if one.denominator > 6 or c == 0:
        return None
    return f"A triangle has its corners at $(0, 0)$, {point(a, b)} and $(k, {c})$. Its area is ${size}$. There are two possible values of $k$. What is the larger one?", max(one, two)


# Two circles on a table and the small one that fits between them, all with whole-number radii
THREE_ON_A_TABLE = [
    (size * m * m, size * n * n, size * m * m * n * n // (m + n) ** 2)
    for m in range(1, 9)
    for n in range(1, 9)
    if m != n and gcd(m, n) == 1
    for size in range(1, 500 // max(m, n) ** 2 + 1)
    if size * m * m * n * n % (m + n) ** 2 == 0
]


@recipe("circles_that_touch", "Geometry", 7, 10, seconds=(170, 140, 200, 270))
@redraw
def circles_that_touch(rng, step):
    x, y, z = (rng.randint(1, 60) for _ in range(3))
    if step == 0:
        area = root(x * y * z * (x + y + z))
        if area is None or max(x, y, z) > 40:
            return None
        return f"Three circles with radii of ${x}$, ${y}$ and ${z}$ cm all touch each other from the outside. What is the area of the triangle between their centres, in cm²?", area
    m, n = coprime_pair(rng, 1, 12)
    size = rng.randint(1, 10)
    one, two = size * m * m, size * n * n
    if step == 1:
        return f"Two circles with radii of ${one}$ cm and ${two}$ cm stand on a flat table and touch each other. How far apart are the two points where they touch the table, in cm?", 2 * size * m * n
    if step == 2:
        one, two, small = rng.choice(THREE_ON_A_TABLE)
        if rng.random() < 0.5:
            return f"Two circles stand on a flat table and touch each other. One of them has a radius of ${one}$ cm. A small circle in the gap between them touches both circles and the table, and has a radius of ${small}$ cm. What is the radius of the other large circle in cm?", two
        return f"Two circles with radii of ${one}$ cm and ${two}$ cm stand on a flat table and touch each other. A small circle in the gap between them touches both circles and the table. What is its radius in cm?", small
    m, n = rng.choice([(1, 1), (1, 2), (2, 1), (1, 3), (3, 1), (2, 3), (3, 2), (1, 4), (4, 1)])
    size = rng.randint(1, 60)
    a, b = size * m, size * n
    if a + b > 200:
        return None
    answer = F(a * b * (a + b), a * a + a * b + b * b)
    return f"Two circles with radii of ${a}$ cm and ${b}$ cm touch each other. Both lie inside a circle with a radius of ${a + b}$ cm and touch it too. One more circle fits between them: it touches the two circles from the outside and the large one from the inside. What is its radius in cm?", answer


@recipe("the_shortest_way", "Geometry", 7, 10, seconds=(130, 200, 180, 210))
@redraw
def the_shortest_way(rng, step):
    a, b, c = rng.choice(SMALL)
    a, b = rng.choice([(a, b), (b, a)])
    if b < 5 or a < 2:
        return None
    x, up = rng.randint(-10, 10), rng.randint(1, b - 1)
    if step == 0:
        return f"You walk from {point(x, up)} to {point(x + a, b - up)}, but you must touch the $x$-axis on the way. How long is the shortest way?", c
    if step == 1:
        touch = x + F(a * up, b)
        if touch.denominator > 12:
            return None
        return f"You walk from {point(x, up)} to {point(x + a, b - up)}, but you must touch the $x$-axis on the way. You take the shortest way. What is the first coordinate of the point where you touch the axis?", touch
    if step == 2:
        side = rng.randint(1, a - 1)
        # The straight way between the mirror images has to cross the y-axis first
        if up * a <= b * side:
            return None
        return f"You walk from {point(side, up)} to {point(a - side, b - up)}. On the way you must first touch the $y$-axis and then the $x$-axis. How long is the shortest way?", c
    wide = rng.randint(1, 20)
    return (
        f"House $A$ lies ${up}$ m from one bank of a straight river, and house $B$ lies ${b - up}$ m from the other bank. The river is ${wide}$ m wide. "
        f"Along the river, the houses are ${a}$ m apart. A bridge must cross the river at a right angle. How long is the shortest way from $A$ to $B$ over the best bridge, in metres?",
        c + wide,
    )


def _middle_triangles() -> list[tuple]:
    """Three lines from the corners cut the sides in m : n, p : q and r : s, going round, and make a small triangle in
    the middle. These are the ones where its part of the whole area is a short fraction."""
    cuts = [(m, n) for m in range(1, 6) for n in range(1, 6) if gcd(m, n) == 1]
    found = []
    for m, n in cuts:
        for p, q in cuts:
            for r, s in cuts:
                part = F((m * p * r - n * q * s) ** 2, (m * p + m * q + n * q) * (p * r + p * s + q * s) * (r * m + r * n + s * n))
                if part and part.denominator <= 100:
                    found.append((m, n, p, q, r, s, part))
    return found


MIDDLE_TRIANGLES = _middle_triangles()


@recipe("lines_from_the_corners", "Geometry", 7, 10, seconds=(170, 200, 220, 300))
@redraw
def lines_from_the_corners(rng, step):
    (m, n), (p, q) = coprime_pair(rng, 1, 9), coprime_pair(rng, 1, 9)
    ratio = F(p * (m + n), q * m)
    start = f"In triangle $ABC$, point $D$ lies on $BC$ with $BD : DC = {m} : {n}$, and point $E$ lies on $CA$ with $AE : EC = {p} : {q}$."
    if step == 0:
        return f"{start} The lines $AD$ and $BE$ cross at $P$, and the line $CP$ meets $AB$ at $F$. How many times as long as $FB$ is $AF$?", F(p * n, q * m)
    if step == 1:
        return f"{start} The lines $AD$ and $BE$ cross at $P$. How many times as long as $PD$ is $AP$?", ratio
    if step == 2:
        part = F(m, m + n) * ratio / (1 + ratio)
        whole = part.denominator * rng.randint(1, 5)
        if whole > 2000:
            return None
        return f"{start} The lines $AD$ and $BE$ cross at $P$. The area of triangle $ABC$ is ${whole}$ cm². What is the area of triangle $ABP$ in cm²?", part * whole
    m, n, p, q, r, s, part = rng.choice(MIDDLE_TRIANGLES)
    return (
        f"In triangle $ABC$, point $D$ lies on $BC$ with $BD : DC = {m} : {n}$, point $E$ on $CA$ with $CE : EA = {p} : {q}$, and point $F$ on $AB$ with $AF : FB = {r} : {s}$. "
        "The lines $AD$, $BE$ and $CF$ make a small triangle in the middle. What part of the area of $ABC$ is its area? Give a fraction.",
        part,
    )


@recipe("the_largest_area", "Geometry", 7, 10, seconds=(150, 170, 200, 270))
@redraw
def the_largest_area(rng, step):
    a, b = rng.randint(3, 60), rng.randint(3, 60)
    if step == 0:
        a, inside = 2 * rng.randint(5, 120), rng.choice((0, 2, 3, 4))
        more = f" The farmer also needs some of it for ${inside}$ fences inside the field, each straight from the river to the opposite side." if inside else ""
        return f"A farmer has ${a}$ m of fence for a field in the shape of a rectangle. One side of the field lies along a straight river and needs no fence.{more} What is the largest area the field can have, in m²?", F(a * a, 4 * (2 + inside))
    if step == 1:
        return f"A triangle has a base of ${a}$ cm and is ${b}$ cm high above it. The angles at the base are smaller than {deg(90)}. A rectangle inside it has one side on the base. What is the largest area the rectangle can have, in cm²?", F(a * b, 4)
    if step == 2:
        x, y = rng.randint(2, 30), rng.randint(2, 30)
        return f"A straight line through the point {point(x, y)} makes a triangle with the two axes, in the part where $x$ and $y$ are positive. What is the smallest area that triangle can have?", 2 * x * y
    # Two pieces of wire bent so the total area is smallest
    # A square with side s and a rectangle, t times as long as wide, share the wire: 4s + 2(t + 1)w = around
    times = rng.randint(2, 6)
    whole = (times + 1) ** 2 + 4 * times
    # Only these lengths can be shared in whole centimetres
    around = whole // gcd(4 * times, whole) * rng.randint(1, 35)
    if around > 500:
        return None
    start = f"You cut a wire of ${around}$ cm into two pieces. You bend one piece into a square, and the other into a rectangle that is ${times}$ times as long as it is wide."
    if rng.random() < 0.5:
        return f"{start} Together, the two shapes have the smallest area they can have. How many cm of the wire went into the square?", F(4 * times * around, whole)
    return f"{start} What is the smallest area the two shapes can have together, in cm²?", F(times * around * around, 4 * whole)


# ---------- Levels 8 to 10 ----------


# For every short side of a small right triangle, the other short sides it can have: 12 goes with 5, 9, 16 and 35
PARTNERS: dict[int, list[int]] = {}
for _a, _b, _ in SMALL:
    PARTNERS.setdefault(_a, []).append(_b)
    PARTNERS.setdefault(_b, []).append(_a)


@recipe("squares_on_a_grid", "Geometry", 8, 10, seconds=(170, 240, 270))
@redraw
def squares_on_a_grid(rng, step):
    m, n = rng.randint(3, 18), rng.randint(3, 18)
    straight_ones = sum((m - k) * (n - k) for k in range(min(m, n)))
    if step == 0:
        return f"A sheet of paper is ruled into small squares, ${m}$ rows of ${n}$. How many squares of any size can you find along the lines?", straight_ones
    if step == 1:
        return f"A sheet of paper is ruled into small squares, ${m}$ rows of ${n}$. How many rectangles that are not squares can you find along the lines?", m * (m + 1) * n * (n + 1) // 4 - straight_ones
    tilted = sum(k * (m - k) * (n - k) for k in range(1, min(m, n)))
    return f"There are ${m}$ rows of ${n}$ dots, all the same distance apart. How many different squares have their four corners on dots? Count the tilted ones too.", tilted


# Pairs of right triangles with the same longest side, so they fit together in one circle
PAIRS = [(one, two) for one in MEDIUM for two in MEDIUM if one[2] == two[2] and one[0] < two[0]]


@recipe("four_points_on_a_circle", "Geometry", 8, 10, seconds=(220, 270, 210))
@redraw
def four_points_on_a_circle(rng, step):
    one, two = rng.choice(PAIRS)
    (ab, bc), (da, cd) = (rng.choice([t[:2], t[1::-1]]) for t in (one, two))
    across = one[2]
    if step == 0:
        return f"The corners of $ABCD$ lie on a circle, in this order. $AB$ is ${ab}$ cm, $BC$ is ${bc}$ cm, $CD$ is ${cd}$ cm, $DA$ is ${da}$ cm and $AC$ is ${across}$ cm. How long is $BD$, in cm?", F(ab * cd + bc * da, across)
    if step == 1:
        return f"The corners of $ABCD$ lie on a circle, in this order. $AB$ is ${ab}$ cm, $BC$ is ${bc}$ cm, $CD$ is ${cd}$ cm and $DA$ is ${da}$ cm. What is the area of $ABCD$ in cm²?", F(ab * bc + cd * da, 2)
    a, b, c = rng.choice(RIGHT_TRIANGLES)
    if c > 200:
        return None
    return f"The corners of $ABCD$ lie on a circle, in this order. The lines $AC$ and $BD$ cross at a right angle. $AB$ is ${a}$ cm and $CD$ is ${b}$ cm. What is the radius of the circle, in cm?", F(c, 2)


@recipe("medians_and_heights", "Geometry", 8, 10, seconds=(210, 260, 300))
@redraw
def medians_and_heights(rng, step):
    if step == 0:
        a, b = rng.randint(4, 60), rng.randint(4, 60)
        # The third side: 5c² = a² + b². The triangle has to exist.
        squared = F(a * a + b * b, 5)
        if squared.denominator > 1 or not (abs(a - b) ** 2 < squared < (a + b) ** 2):
            return None
        return f"In triangle $ABC$, $M$ is the middle of $BC$ and $N$ is the middle of $AC$. The lines $AM$ and $BN$ cross at a right angle. $BC$ is ${a}$ cm and $AC$ is ${b}$ cm. What is $AB^2$?", squared
    if step == 1:
        a, b, c, area = whole_triangle(rng)
        size = rng.choice([1, 1, 2, 3])
        a, b, c = size * a, size * b, size * c
        return f"In a triangle, a line is drawn from each corner to the middle of the opposite side. These three lines are ${a}$, ${b}$ and ${c}$ cm long. What is the area of the triangle in cm²?", F(4 * area * size * size, 3)
    a, b, c, area = whole_triangle(rng) if rng.random() < 0.7 else (*(t := rng.choice(SMALL)), t[0] * t[1] // 2)
    size = rng.randint(1, 6)
    heights = [F(2 * area * size, side) for side in (a, b, c)]
    if any(height.denominator > 5 or height > 200 for height in heights):
        return None
    listed = [f"${height.numerator}$" if height.denominator == 1 else f"${frac(height.numerator, height.denominator)}$" for height in heights]
    return f"The three heights of a triangle are {listed[0]}, {listed[1]} and {listed[2]} cm. What is the area of the triangle in cm²?", area * size * size


@recipe("folded_paper", "Geometry", 8, 10, seconds=(240, 240, 240))
@redraw
def folded_paper(rng, step):
    a, b, c = rng.choice(MEDIUM)
    if step == 0:
        a, b = sorted(rng.sample(range(3, 91), 2))
        area = F(a * a + b * b, 2 * b) * a / 2
        return f"A sheet of paper is ${b}$ cm long and ${a}$ cm wide. You fold it along the line from one corner to the opposite corner. What is the area of the part where the paper lies double, in cm²?", area
    if step == 1:
        if rng.random() < 0.5:
            a, b = sorted(rng.sample(range(3, 60), 2))
            return f"A sheet of paper is ${b}$ cm long and ${a}$ cm wide. You fold it so that one corner lies exactly on the opposite corner. How far are the ends of the fold from the nearest corner, in cm?", F(b * b - a * a, 2 * b)
        crease = F(a * c, b)
        return f"A sheet of paper is ${b}$ cm long and ${a}$ cm wide. You fold it so that one corner lies exactly on the opposite corner. How long is the fold, in cm?", crease
    # The corner D is folded onto the side BC. AE = AD, so triangle ABE has a right angle at B.
    a, b = rng.choice([(a, b), (b, a)])
    rest = c - a
    part = F(b * b + rest * rest, 2 * b)
    return f"A rectangular sheet of paper $ABCD$ has $AB = {b}$ cm and $BC = {c}$ cm. You fold it along a line through $A$, so that corner $D$ lands on the side $BC$. The fold meets the side $CD$ at $F$. How long is $DF$, in cm?", part


@recipe("balls_and_cones", "Geometry", 8, 10, seconds=(200, 190, 260))
@redraw
def balls_and_cones(rng, step):
    a, b, c = rng.choice(SMALL)
    a, b = rng.choice([(a, b), (b, a)])
    if step == 0:
        return f"A cone is ${b}$ cm high, and its round bottom has a radius of ${a}$ cm. What is the radius of the largest ball that fits inside it, in cm?", F(a * b, a + c)
    if step == 1:
        r, h = rng.randint(2, 40), rng.randint(2, 60)
        radius = F(r * r + h * h, 2 * h)
        return f"A cone is ${h}$ cm high, and its round bottom has a radius of ${r}$ cm. It fits exactly inside a ball: its tip and the whole edge of its bottom touch the ball. What is the radius of the ball, in cm?", radius
    # The side from top to bottom is exactly as long as the two radii together
    high, low = sorted(rng.sample(range(2, 61), 2))
    tall = root(4 * low * high)
    start = (
        f"The top of a cone is cut off, parallel to the bottom. The round bottom has a radius of ${low}$ cm and the round top a radius of ${high}$ cm. "
        "A ball fits inside exactly: it touches the bottom, the top and the side all around."
    )
    if tall is not None and tall.denominator == 1 and rng.random() < 0.7:
        volume = F(tall * (low * low + low * high + high * high), 3)
        if volume <= 10_000:
            return f"{start} The volume of the cut cone is $k\\pi$ cm³. What is $k$?", volume
        return f"{start} How high is the cut cone, in cm?", tall
    return f"{start} The area of the outside of the cut cone, with the bottom and the top, is $k\\pi$ cm². What is $k$?", low * low + high * high + (low + high) ** 2


@recipe("distances_to_a_point", "Geometry", 8, 10, seconds=(130, 220, 300))
@redraw
def distances_to_a_point(rng, step):
    if step == 0:
        # P is y from AB, x from DA, a from BC and b from CD
        y = rng.choice([leg for leg, others in PARTNERS.items() if len(others) > 1])
        x, a = rng.sample(PARTNERS[y], 2)
        b = rng.choice(PARTNERS[a])
        if b == y or x * x + b * b > 20_000:
            return None
        pa, pb, pc = root(x * x + y * y), root(a * a + y * y), root(a * a + b * b)
        return f"Point $P$ lies inside the rectangle $ABCD$. $PA$ is ${pa}$ cm, $PB$ is ${pb}$ cm and $PC$ is ${pc}$ cm. What is $PD^2$?", x * x + b * b
    if step == 1:
        x, y, z = (rng.randint(1, 30) for _ in range(3))
        return f"All three sides of a triangle are equally long. A point inside it is ${x}$ cm, ${y}$ cm and ${z}$ cm away from the three sides. The area of the triangle is $k\\sqrt{{3}}$ cm². What is $k$?", F((x + y + z) ** 2, 3)
    side, x, y = rng.randint(3, 30), rng.randint(1, 29), rng.randint(1, 29)
    if x >= side or y >= side or x == y:
        return None
    pa, pb, pc = x * x + y * y, (side - x) ** 2 + y * y, (side - x) ** 2 + (side - y) ** 2
    # The other square that fits these distances must have P outside, or the question has two answers
    p, q = pa - pb, pb - pc
    other = F(p * p + q * q, 2 * side * side)
    if other != side * side and other > 0 and abs(p) < other and abs(q) < other:
        return None
    return f"Point $P$ lies inside the square $ABCD$, with $PA^2 = {pa}$, $PB^2 = {pb}$ and $PC^2 = {pc}$. What is the area of the square?", side * side
