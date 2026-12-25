# tests/brute_geometry.py
"""A second way to solve the geometry recipes, from the text alone. Where a recipe uses a formula, this puts the
shape on real coordinates and measures it, adds up many thin pieces, tries every case, or searches for the value that fits."""

import re
from fractions import Fraction as F
from itertools import combinations
from math import acos, atan2, cos, degrees, dist, hypot, isqrt, pi, radians, sin, sqrt, tan

# These take a while, so the tests try fewer of them
SLOW = {"cut_by_a_bisector", "circles_with_coordinates", "circles_that_touch", "the_shortest_way", "angles_in_a_regular_shape", "lines_in_a_trapezium"}


def nums(text):
    """All the numbers in a question, without the small 2 and 3 of squares and cubes."""
    text = re.sub(r"\^\{?\d\}?|\\sqrt\{3\}", "", text)
    text = re.sub(r"\\frac\{(\d+)\}\{(\d+)\}", r"\1/\2", text)
    return [F(n) for n in re.findall(r"(?<![\w.])-?\d+(?:\.\d+|/\d+)?", text)]


def floats(text):
    return [float(n) for n in nums(text)]


def spots(text):
    """Every point with numbers for coordinates, like (3, -4)"""
    return [(int(x), int(y)) for x, y in re.findall(r"\((-?\d+), (-?\d+)\)", text)]


def bisect(function, low, high):
    """Where a function crosses zero"""
    low, high = float(low), float(high)
    rising = function(low) < 0
    for _ in range(200):
        middle = (low + high) / 2
        if (function(middle) < 0) == rising:
            low = middle
        else:
            high = middle
    return low


def lowest(function, low, high):
    """The smallest value of a function with a single dip"""
    for _ in range(200):
        one, two = low + (high - low) / 3, high - (high - low) / 3
        low, high = (low, two) if function(one) < function(two) else (one, high)
    return function(low)


def total(function, low, high, pieces=200):
    """Adds up thin slices with Simpson's rule, which is exact for the round and slanted solids here."""
    step = (high - low) / pieces
    return step / 3 * sum(function(low + i * step) * (1 if i in (0, pieces) else 4 if i % 2 else 2) for i in range(pieces + 1))


def angle(p, q, r):
    """The angle at q between p and r, in degrees"""
    one, two = atan2(p[1] - q[1], p[0] - q[0]), atan2(r[1] - q[1], r[0] - q[0])
    turned = abs(degrees(one - two)) % 360
    return min(turned, 360 - turned)


def area_of(corners):
    return abs(sum(x * v - u * y for (x, y), (u, v) in zip(corners, corners[1:] + corners[:1]))) / 2


def triangle(a, b, c):
    """Corners A, B, C of a triangle with BC = a, CA = b and AB = c. B is at the start, C to its right."""
    x = (a * a + c * c - b * b) / (2 * a)
    return (x, sqrt(max(0.0, c * c - x * x))), (0.0, 0.0), (float(a), 0.0)


def meet(p, q, r, s):
    """Where the line pq crosses the line rs"""
    (a, b), (c, d) = (q[0] - p[0], q[1] - p[1]), (s[0] - r[0], s[1] - r[1])
    t = ((r[0] - p[0]) * d - (r[1] - p[1]) * c) / (a * d - b * c)
    return p[0] + t * a, p[1] + t * b


def between(p, q, share):
    return p[0] + share * (q[0] - p[0]), p[1] + share * (q[1] - p[1])


def around_center(size, turned):
    return size * cos(radians(turned)), size * sin(radians(turned))


def far_from_line(p, a, b):
    """How far p is from the line ab"""
    return abs((b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])) / dist(a, b)


# ---------- Levels 1 to 4 ----------


def angles_at_a_point(t):
    n = nums(t)
    if "x" in t.split("They are")[-1] and "They are" in t:
        (a, b), (c, d) = ((int(p or 1), int(s + q)) for p, s, q in re.findall(r"\((\d*)x ([+-]) (\d+)\)", t))
        x = next(x for x in range(1, 200) if a * x + b + c * x + d == 180)
        return max(a * x + b, c * x + d)
    return next(x for x in range(1, 360) if sum(n) + x == (180 if "straight" in t else 360))


def side_and_perimeter(t):
    n = nums(t)
    if "square" in t:
        return ((n[0] + n[1] + n[0] + n[1]) / 4) ** 2
    if "times as long" in t:
        wide = next(w for w in range(1, 100) if n[0] * w + w + n[0] * w + w == n[1])
        return n[0] * wide * wide
    return next(b for b in range(1, 200) if 2 * n[1] + 2 * b == n[0])


def triangle_height(t):
    if "right triangle" in t:
        a, b, _ = floats(t)
        return far_from_line((0, 0), (a, 0), (0, b))
    a, b = nums(t)
    if "height of" in t:
        # Wherever the tip is, the area stays the same
        return area_of([(0.0, 0.0), (float(a), 0.0), (3.7, float(b))])
    return next(h for h in range(1, 200) if b * h == 2 * a)


def slanted_shapes(t):
    n = floats(t)
    if "parallelogram" in t:
        a, b, _, h = n
        lean = sqrt(b * b - h * h)
        return area_of([(0, 0), (a, 0), (a + lean, h), (lean, h)])
    if "area of" in t.split(".")[0]:
        size, h, a = n
        return bisect(lambda b: area_of([(0, 0), (a, 0), (b + 2, h), (2, h)]) - size, 0, 500)
    a, b, h = n
    return area_of([(0, 0), (a, 0), (b + 2, h), (2, h)])


def polygon_angles(t):
    n = nums(t)
    if "In a polygon" in t:
        # The only whole number of sides that leaves an angle between 0 and 180
        return next(180 * k - n[-1] for k in range(1, 100) if 0 < 180 * k - n[-1] < 180)
    if "sides" in t:
        sides, one = n
        return (180 * (sides - 2) - one) / (sides - 1)
    # Walking around any shape turns you 360 degrees
    turned = sum(180 - x for x in n)
    return 180 - (360 - turned)


def circle_size(t):
    n = floats(t)
    if "pond" in t:
        r, wide = n
        return total(lambda x: 2 * pi * x, r, r + wide) / pi
    if "radius" in t:
        r = n[0]
    elif t.startswith("The edge"):
        r = bisect(lambda x: 2 * x - n[0], 0, 1000)
    else:
        r = bisect(lambda x: x * x - n[0], 0, 1000)
    return 2 * r if "Its edge is" in t else total(lambda x: 2 * x, 0, r)


def block_and_tank(t):
    n = nums(t)
    if "tank" in t:
        return n[2] * n[3] / (n[0] * n[1])
    a, b, c = map(int, n)
    if "volume" in t:
        return sum(a * b for _ in range(c))
    return sum(2 * x * y for x, y in combinations((a, b, c), 2))


def moving_points(t):
    x, y = spots(t)[0]
    if "moves" in t:
        right, down = nums(t)[-2:]
        return (x + right) + (y - down)
    if "reflected" in t:
        letter, at = re.search(r"\$([xy]) = (-?\d+)\$", t).groups()
        # The mirror is halfway
        start = x if letter == "x" else y
        return next(m for m in range(-100, 100) if m + start == 2 * int(at))
    p, q = spots(t)[1]
    moved = complex(p, q) + complex(x - p, y - q) * 1j
    return F(round(moved.real if "first" in t else moved.imag))


def equal_sides(t):
    given = float(nums(t)[0])
    ask = t.rsplit(".", 1)[1]

    def shape(top):
        a, b, c = (0.0, 0.0), around_center(1, 270 - top / 2), around_center(1, 270 + top / 2)
        if "in half" in t:
            half = meet(a, c, b, _halfway(a, b, c))
            return {"$A$": angle(b, a, c), "$BDC$": angle(b, half, c)}
        d = (c[0] + (c[0] - b[0]), c[1])
        if "Point $D$ lies on" in t:
            # The other point of the line AC that is as far from B as C is
            share = bisect(lambda s: dist(b, between(c, a, s)) - dist(b, c), 1e-9, 1) if top < 60 else 0
            d = between(c, a, share)
        return {"$A$": angle(b, a, c), "$B$": angle(a, b, c), "$ACD$": angle(a, c, d), "$ABD$": angle(a, b, d)}

    known = re.search(r"(\$\w+\$)(?:,)?(?: is| is) \$\d+\^", t.replace("the angle at ", "").replace("angle ", ""))[1]
    wanted = re.search(r"(\$\w+\$)\?", ask)[1]
    top = bisect(lambda x: shape(x)[known] - given, 0.5, 59.99 if "Point $D$ lies on" in t else 179.99)
    return shape(top)[wanted]


def parallel_lines(t):
    if "x + " in t:
        (a, b), (c, d) = ((int(p or 1), int(q)) for p, q in re.findall(r"\((\d*)x \+ (\d+)\)", t))
        x = next(x for x in range(1, 200) if (a + c) * x + b + d == 180)
        return min(a * x + b, c * x + d)
    n = floats(t)
    if "Point $E$" in t:
        up, down = n
        # E is 1 below the upper line and 1 above the lower one, or anywhere else
        e = (3.0, 0.0)
        a, c = (3 - 1 / tan(radians(up)), 1.0), (3 - 2 / tan(radians(down)), -2.0)
        return angle(a, e, c)
    slope = around_center(1, n[0])
    # The third line goes up at this angle and crosses the lines y = 0 and y = 1
    low, high = (0.0, 0.0), (slope[0] / slope[1], 1.0)
    side = -1 if "opposite" in t else 1
    return angle((high[0] + side * 5, 1.0), high, low)


# ---------- Levels 2 to 7 ----------


def painted_block(t):
    a, b, c = map(int, nums(t)[:3])
    painted = []
    for x in range(a):
        for y in range(b):
            for z in range(c):
                sides = (x == 0) + (x == a - 1) + (y == 0) + (y == b - 1) + (z == c - 1) + (z == 0 and "not the bottom" not in t)
                painted.append(sides)
    return painted.count(0 if "no paint" in t else 2 if "exactly two" in t else 1)


def points_between(t):
    p = spots(t)
    if "How far" in t:
        return F(isqrt((p[0][0] - p[1][0]) ** 2 + (p[0][1] - p[1][1]) ** 2))
    if "middle" in t:
        return F(p[0][0] + p[1][0], 2) + F(p[0][1] + p[1][1], 2)
    if "parallelogram" in t:
        # From C to D is the same step as from B to A
        a, b, c = p
        return c["second" in t] + a["second" in t] - b["second" in t]
    m, n = (int(x) for x in re.search(r"= (\d+) : (\d+)", t).groups())
    return sum(p[0]) + F(m, m + n) * (sum(p[1]) - sum(p[0]))


def across_the_shape(t):
    n = floats(t)
    if "One side of a rectangle" in t:
        return bisect(lambda x: hypot(n[0], x) - n[1], 0, n[1])
    if "rectangle" in t:
        return hypot(n[0], n[1])
    if "All four sides of a shape are $" in t:
        return 2 * bisect(lambda x: dist((n[1] / 2, 0), (0, x)) - n[0], 0, n[0])
    if "All four sides" in t:
        return 4 * dist((n[0] / 2, 0), (0, n[1] / 2))
    if "trapezium" in t:
        top, low, side = n
        lean = (low - top) / 2
        h = bisect(lambda x: hypot(lean, x) - side, 0, 1000)
        return area_of([(0, 0), (low, 0), (low - lean, h), (lean, h)])
    return area_of(triangle(n[1], n[0], n[0]))


def pie_slices(t):
    n = floats(t)
    if "cone" in t:
        slant, turned = n
        r = slant * turned / 360
        h = bisect(lambda x: hypot(r, x) - slant, 0, 1000)
        return h if "How high" in t else total(lambda x: (r * x / h) ** 2, 0, h)
    if "How many degrees" in t:
        area, edge = n
        # The area is half the radius times the edge
        r = bisect(lambda x: x * edge / 2 - area, 0, 10**5)
        return bisect(lambda x: 2 * r * x / 360 - edge, 0, 1000)
    r, turned = n
    if "curved edge is $k" in t:
        return total(lambda x: r, 0, radians(turned)) / pi
    return total(lambda x: x * radians(turned), 0, r) / pi


def third_side(t):
    n = [int(x) for x in nums(t)]
    if "equal sides" in t:
        whole = n[-1]
        return len({tuple(sorted((x, x, whole - 2 * x))) for x in range(1, whole) if 0 < whole - 2 * x < 2 * x})
    a, b = n[:2]
    fits = [c for c in range(1, a + b + 1) if a + b > c and a + c > b and b + c > a]
    if "larger than" in t:
        fits = [c for c in fits if max(degrees(acos((x * x + y * y - z * z) / (2 * x * y))) for x, y, z in ((a, b, c), (b, c, a), (a, c, b))) > 90 + 1e-9]
    return len(fits)


def angles_in_a_circle(t):
    n = floats(t)
    if "x + " in t:
        (a, b), (c, d) = ((int(p or 1), int(q)) for p, q in re.findall(r"\((\d*)x \+ (\d+)\)", t))
        x = next(x for x in range(1, 200) if (a + c) * x + b + d == 180)
        return a * x + b

    def on(turned):
        return around_center(1, turned)

    if "centre at $O$" in t:
        middle = 2 * n[0] if "$ACB$ is" in t else n[0]
        a, b = on(0), on(middle)
        return angle(a, (0, 0), b) if "angle $AOB$?" in t else angle((0, 0), a, b)
    if "touch the circle" in t:

        def shape(middle):
            # A and B are this far apart as seen from the centre
            a, b, c = on(-middle / 2), on(middle / 2), on(180 + 7)
            p = (1 / cos(radians(middle / 2)), 0.0)
            return angle(a, p, b), angle(a, c, b)

        given = 0 if "$APB$ is" in t else 1
        middle = bisect(lambda x: shape(x)[given] - n[0], 0.01, 179.9)
        return shape(middle)[1 - given]
    near, far = n
    if "inside it" in t:
        # In the order A, C, B, D
        a, c, b = on(0), on(near), on(near + 77)
        d = on(near + 77 + far) if near + 77 + far < 355 else None
        if d is None:
            b, d = on(near + 5), on(near + 5 + far)
        p = meet(a, b, c, d)
        return angle(a, p, c)
    # A at the top of the near part, C at its bottom, B and D the same for the far part
    a, c, b, d = on(near / 2 + 11), on(-near / 2 + 11), on(180 - far / 2), on(180 + far / 2)
    p = meet(a, b, c, d)
    return angle(a, p, c)


def round_solids(t):
    n = floats(t)
    if "glass" in t:
        full = n[0]
        part = float(nums(t)[1])
        return full * total(lambda x: x * x, 0, part) / total(lambda x: x * x, 0, 1)
    if "cylinder with a radius of" in t and "How many balls" in t:
        r, h, ball = n
        return total(lambda x: r * r, 0, h) / total(lambda x: ball * ball - x * x, -ball, ball)
    if "tin" in t:
        r, h = n
        return total(lambda x: r * r, 0, h) if "volume" in t else 2 * total(lambda x: 2 * x, 0, r) + 2 * r * h
    if "ball" in t:
        ball, tin = n
        volume = total(lambda x: ball * ball - x * x, -ball, ball)
        return bisect(lambda h: tin * tin * h - volume, 0, 10**5)
    known, slant = n
    other = bisect(lambda x: hypot(known, x) - slant, 0, 1000)
    h, r = (known, other) if "cm high" in t else (other, known)
    if "slanted outside" in t:
        # Thin rings from the tip down to the edge
        return total(lambda x: 2 * r * x / slant, 0, slant)
    return total(lambda x: (r * x / h) ** 2, 0, h)


def _slanted(t):
    """The numbers m and k of every line y = mx + k"""
    found = []
    for size, rest in re.findall(r"\$y = (-?\d*)x(?: ([+-] \d+))?\$", t):
        found.append((F({"": 1, "-": -1}.get(size, size)), F((rest or "0").replace(" ", ""))))
    return found


def lines_that_cross(t):
    if "= " in t and "two axes" in t:
        one, two, end = re.search(r"\$(\d*)x \+ (\d*)y = (\d+)\$", t).groups()
        return area_of([(0, 0), (F(int(end), int(one or 1)), 0), (0, F(int(end), int(two or 1)))]) + 0.0
    (m, k), (n, j) = _slanted(t)
    x = (j - k) / (m - n)
    if "add its two" in t:
        return x + m * x + k
    # Slices of the triangle that lie flat, from the x-axis up to the crossing
    top = m * x + k
    return float(total(lambda y: float(abs((y - k) / m - (y - j) / n)), F(0), top))


def lines_in_a_circle(t):
    n = floats(t)
    if "doorway" in t:
        wide, high = n
        # The edge of the door and the top are equally far from the centre
        return bisect(lambda r: hypot(wide / 2, r - high) - r, wide / 2 - 1e-9, 10**5) if high < wide / 2 else None
    if "Two parallel" in t:
        r, one, two = n
        d1, d2 = (bisect(lambda d: hypot(d, x / 2) - r, 0, r) for x in (one, two))
        return abs(d1 - d2) if "same side" in t else d1 + d2
    if "Two circles" in t:
        r1, r2, apart = n
        p = triangle(apart, r2, r1)[0]
        return 2 * p[1]
    r, away = n
    return 2 * bisect(lambda x: hypot(away, x) - r, 0, r)


def special_angles(t):
    n = floats(t)
    if "hexagon are" in t:
        return area_of([around_center(n[0], 60 * i) for i in range(6)]) / sqrt(3)
    if "regular hexagon" in t:
        return area_of([around_center(sqrt(n[0]), 60 * i) for i in range(6)]) / sqrt(3)
    if "right triangle" in t:
        long = n[1]
        return area_of([(0, 0), (long * cos(radians(60)), 0), (0, long * sin(radians(60)))]) / sqrt(3)
    if "All three" in t:
        return area_of(triangle(n[0], n[0], n[0])) / sqrt(3)
    a, b, turned = n
    p, q = (a, 0.0), around_center(b, turned)
    return area_of([(0.0, 0.0), p, q]) if "area of the triangle" in t else dist(p, q) ** 2


def a_square_that_fits(t):
    n = floats(t)
    if "The square has an area" in t:
        r = dist((0, 0), (sqrt(n[0]) / 2, sqrt(n[0])))
        return total(lambda x: 2 * x, 0, r) / 2
    if "half circle" in t:
        r = bisect(lambda x: x * x / 2 - n[0], 0, 1000)
        side = bisect(lambda s: hypot(s / 2, s) - r, 0, r)
        return side * side
    if "shares the corner" in t:
        a, b = n
        return bisect(lambda s: s / a + s / b - 1, 0, max(a, b))
    if "right triangle" in t:
        # The two angles at the longest side add up to a right angle
        corner = lambda side, piece: atan2(side, piece) - pi / 4
        if "How long are the sides of the square" in t:
            return bisect(lambda s: corner(s, n[0]) + corner(s, n[1]), 0, 10**4)
        side, piece = n
        return piece + side + bisect(lambda y: corner(side, piece) + corner(side, y), 0, 10**4)
    if "sides of" in t:
        return dist((0, 0), (n[0] / 2, n[0] / 2)) ** 2
    return area_of([around_center(n[0], 90 * i) for i in range(4)])


# ---------- Levels 5 to 8 ----------


def height_in_a_right_triangle(t):
    n = floats(t)

    def shape(ac, cb):
        a, b, c = (float(ac), 0.0), (0.0, float(cb)), (0.0, 0.0)
        cd = far_from_line(c, a, b)
        ad = sqrt(ac * ac - cd * cd)
        return ad, cd, dist(a, b)

    if "$AD$ is" in t and "$DB$ is" in t:
        ad, db = n
        return bisect(lambda h: angle((-ad, 0), (0, h), (db, 0)) - 90, 0.001, 1000)
    ac, other = n
    place = 0 if "$AD$ is" in t else 1
    cb = bisect(lambda x: shape(ac, x)[place] - other, 1e-6, 10**6)
    ad, _, ab = shape(ac, cb)
    return ab - ad if place == 0 else ab


def lines_in_a_trapezium(t):
    n = floats(t)
    if "two pieces" in t:

        def middle_line(big, small):
            half = (big + small) / 4
            # The trapezium is 1 high. Its width at height y goes evenly from big to small.
            wide = lambda y: big + (small - big) * y
            return wide(bisect(lambda y: total(wide, 0, y, 2) - half, 0, 1))

        if "How long is the other one" in t:
            line, side = n
            return bisect(lambda x: middle_line(side, x) - line, 1e-6, 1000)
        return middle_line(*n)
    if "Triangle $ABP$" in t:
        one, two = n

        def shape(b):
            # AB is 1 long, CD is b long, and the height makes ABP the right size
            a_, b_, c_, d_ = (0.0, 0.0), (1.0, 0.0), (0.3 + b, 1.0), (0.3, 1.0)
            p = meet(a_, c_, b_, d_)
            scale = one / area_of([a_, b_, p])
            return scale * area_of([c_, d_, p]), scale * area_of([a_, b_, c_, d_])

        return shape(bisect(lambda b: shape(b)[0] - two, 1e-6, 1000))[1]
    a, b = n[:2]
    corners = (0.0, 0.0), (a, 0.0), (1.7 + b, 5.0), (1.7, 5.0)
    p = meet(corners[0], corners[2], corners[1], corners[3])
    if "How long is $AP$" in t:
        return n[2] * dist(corners[0], p) / dist(corners[0], corners[2])
    flat = (p, (p[0] + 1, p[1]))
    return abs(meet(*flat, corners[1], corners[2])[0] - meet(*flat, corners[0], corners[3])[0])


def _circles_of(a, b, c):
    """The centres of the circle inside and the circle through the corners, with their radii"""
    p, q, r = triangle(a, b, c)
    around = a + b + c
    inside = tuple((a * p[i] + b * q[i] + c * r[i]) / around for i in (0, 1))
    # Equally far from all three corners
    x = a / 2
    y = bisect(lambda y: hypot(x, y) - dist((x, y), p), -10**5, 10**5)
    return inside, far_from_line(inside, q, r), (x, y), hypot(x, y)


def circle_in_a_triangle(t):
    a, b, c = floats(t)[:3]
    inside, small, outside, large = _circles_of(a, b, c)
    if "Its" not in t and "$d^2$" in t:
        return dist(inside, outside) ** 2
    return large if "goes through its three corners" in t else small


def lines_that_touch_a_circle(t):
    n = floats(t)
    if "nearest point" in t:
        r, gap = n
        # Turn the touching point until the two lines make a right angle
        p = (r + gap, 0.0)
        turned = bisect(lambda x: angle((0, 0), around_center(r, x), p) - 90, 0.001, 89.99)
        return dist(around_center(r, turned), p)
    if "$CP$" in t:
        ap, pb, cp = n
        # A circle through A, B and C: AB lies flat with P at the start, C straight below P
        x = (pb - ap) / 2
        y = bisect(lambda y: dist((x, y), (pb, 0)) - dist((x, y), (0, -cp)), -10**5, 10**5)
        r = dist((x, y), (pb, 0))
        return cp + y + sqrt(r * r - x * x)
    if "$PA$" in t:
        # Any circle through A and B works: take one with its centre 40 above the line
        def touching(near, far):
            x, y = (near + far) / 2, 40.0
            r = dist((x, y), (near, 0))
            return sqrt(x * x + y * y - r * r)

        if "How long is $PT$" in t:
            return touching(n[0], n[0] + n[1])
        pt, pa = n
        return bisect(lambda ab: touching(pa, pa + ab) - pt, 0, 10**5)
    one, two, apart = n
    # Tilt the line until both centres are the right distance from it
    gap = one - two if "same side" in t else one + two
    tilt = bisect(lambda x: apart * sin(radians(x)) - gap, 0, 90)
    return apart * cos(radians(tilt))


def _cut_in_half(a, b, c):
    """The corners, and where the line that halves the angle at A meets BC"""
    p, q, r = triangle(a, b, c)
    share = bisect(lambda s: angle(q, p, between(q, r, s)) - angle(r, p, between(q, r, s)), 0, 1)
    return p, q, r, between(q, r, share)


def cut_by_a_bisector(t):
    n = floats(t)
    if "perimeter" in t:
        bd, dc, ab = n
        ac = bisect(lambda x: dist(_cut_in_half(bd + dc, x, ab)[3], (0, 0)) - bd, abs(ab - bd - dc) + 1e-7, ab + bd + dc - 1e-7)
        return bd + dc + ab + ac
    c, b, a = n
    p, q, r, d = _cut_in_half(a, b, c)
    if "How long is $BD$" in t:
        return dist(q, d)
    if "$AD^2$" in t:
        return dist(p, d) ** 2
    middle = meet(p, d, q, _halfway(p, q, r))
    return dist(p, middle) / dist(middle, d)


def _halfway(p, q, r):
    """A point on the line that halves the angle at q"""
    one, two = ((x[0] - q[0], x[1] - q[1]) for x in (p, r))
    one, two = ((x / hypot(x, y), y / hypot(x, y)) for x, y in (one, two))
    return q[0] + one[0] + two[0], q[1] + one[1] + two[1]


def pyramids(t):
    n = floats(t)
    if "cut off" in t:
        h, low, high = n
        return total(lambda y: (low + (high - low) * y / h) ** 2, 0, h)
    if "rectangle of" in t:
        a, b, edge = n
        h = bisect(lambda y: hypot(a / 2, b / 2, y) - edge, 0, edge)
        return h if "How high" in t else total(lambda y: a * b * (1 - y / h) ** 2, 0, h)
    a, h = n
    if "What is $e^2$" in t:
        return hypot(a / 2, a / 2, h) ** 2
    if "middle of a side" in t:
        h = bisect(lambda y: hypot(a / 2, y) - n[1], 0, n[1])
    if "volume" in t:
        return total(lambda y: (a * (1 - y / h)) ** 2, 0, h)
    return a * a + 4 * area_of([(0, 0), (a, 0), (a / 2, hypot(h, a / 2))])


def _tilted_lines(t):
    """The numbers a, b and c of every line ax + by = c"""
    found = []
    for one, sign, two, end in re.findall(r"\$(-?\d*)x ([+-]) (\d*)y = (-?\d+)\$", t):
        found.append((float({"": 1, "-": -1}.get(one, one)), float(sign + (two or "1")), float(end)))
    return found


def points_and_lines(t):
    lines = _tilted_lines(t)
    a, b, end = lines[0]
    along = lambda s, line=lines[0]: (s, (line[2] - line[0] * s) / line[1])
    if "How far apart" in t:
        start = along(0.0)
        return lowest(lambda s: dist(start, along(s, lines[1])), -500, 500)
    p = spots(t)[0]
    if "reflected" in t:
        # Walk to the nearest point of the line, and then just as far again
        low, high = -500.0, 500.0
        for _ in range(300):
            one, two = low + (high - low) / 3, high - (high - low) / 3
            low, high = (low, two) if dist(p, along(one)) < dist(p, along(two)) else (one, high)
        near = along(low)
        return 2 * near["second" in t] - p["second" in t]
    if "radius" in t:
        r = float(re.search(r"radius of \$(\d+)\$", t)[1])
        middle = p[0] - a * (a * p[0] + b * p[1] - end) / (a * a + b * b)
        left = bisect(lambda s: dist(p, along(s)) - r, middle - 10**4, middle)
        right = bisect(lambda s: dist(p, along(s)) - r, middle, middle + 10**4)
        return dist(along(left), along(right))
    return lowest(lambda s: dist(p, along(s)), -500, 500)


def circles_with_coordinates(t):
    one, two, rest = re.search(r"y\^2 ([+-] \d+)x ([+-] \d+)y(?: ([+-] \d+))? = 0", t).groups()
    one, two, rest = (float((x or "0").replace(" ", "")) for x in (one, two, rest))
    value = lambda x, y: x * x + y * y + one * x + two * y + rest
    # The middle of the circle is where the left side is smallest
    x, y = -one / 2, -two / 2
    r = bisect(lambda s: value(x + s, y), 0, 1000)
    if "What is the radius" in t:
        return r
    p = spots(t)[0]
    if "nearest" in t:
        return abs(dist(p, (x, y)) - r)

    def inside(turned):
        """How long the part of a line through p in this direction is"""
        u, v = around_center(1, turned)
        way = lambda s: value(p[0] + s * u, p[1] + s * v)
        return bisect(way, 0, 1000) - bisect(way, -1000, 0)

    start = min(range(0, 180, 3), key=inside)
    return lowest(inside, start - 3, start + 3)


# ---------- Levels 6 to 9 ----------


def where_a_circle_touches(t):
    if "$BD$" in t:
        c, a, b = floats(t)
        return _circles_of(a, b, c)[0][0]
    if "$ABCD$" in t:
        r, ab, cd = nums(t)
        # Four triangles from the centre. The other two sides are together as long as these two.
        return sum(side * r / 2 for side in (ab, cd, ab + cd))
    m, n = floats(t)
    # Both short sides are the radius longer than these pieces
    r = bisect(lambda x: hypot(m + x, n + x) - (m + n), 0, m + n)
    return (m + r) * (n + r) / 2


def two_sides_and_an_angle(t):
    n = floats(t)
    if "How long is the third" in t:
        a, b, turned = n
        return dist((a, 0), around_center(b, turned))
    if "lie on a circle" in t:
        _, a, b, cd = n
        ac = dist((a, 0), around_center(b, 60))
        # The angle at D is the other 120 degrees
        return bisect(lambda x: dist((cd, 0), around_center(x, 120)) - ac, 0, 1000)
    c, a, b = n[:3]
    p, q, r = triangle(a, b, c)
    return dist(p, ((a / 2) if "middle" in t else n[3], 0)) ** 2


def angles_in_a_regular_shape(t):
    n = [int(x) for x in nums(t)]
    sides = n[0]
    corner = lambda k: around_center(1, 360 * k / sides)
    if "How many of these" in t or "In how many" in t:
        # Exact: an angle is right when it looks at half of the circle
        found = {"right": 0, "larger": 0, "smaller": 0}
        for i, j, k in combinations(range(sides), 3):
            widest = 2 * max(j - i, k - j, sides - k + i)
            found["right" if widest == sides else "larger" if widest > sides else "smaller"] += 1
        return found["right" if "right angle" in t else "larger" if "larger than" in t else "smaller"]
    if "Lines are drawn" in t:
        j, i, k = n[4:7]
        return angle(corner(i), corner(j), corner(k))
    i, j, k, m = n[4:8]
    one, two = (atan2(q[1] - p[1], q[0] - p[0]) for p, q in ((corner(i), corner(j)), (corner(k), corner(m))))
    turned = abs(degrees(one - two)) % 180
    return min(turned, 180 - turned)


# ---------- Levels 7 to 10 ----------


def inside_a_box(t):
    a, b, c = floats(t)[:3]
    if "room" in t:
        return hypot(hypot(a, b), c)
    if "ball" in t:
        return 4 * dist((0, 0, 0), (a / 2, b / 2, c / 2)) ** 2
    if "ant" in t:
        # Over one edge: pick the edge, and where the ant crosses it
        ways = []
        for x, y, z in ((a, b, c), (b, a, c), (a, c, b), (c, a, b), (b, c, a), (c, b, a)):
            ways.append(lowest(lambda s, x=x, y=y, z=z: hypot(s, y) + hypot(x - s, z), 0, x))
        return min(ways) ** 2
    # The volume of the corner, seen from two sides
    p, q, r = (a, 0, 0), (0, b, 0), (0, 0, c)
    flat = area_of(triangle(dist(p, q), dist(q, r), dist(p, r)))
    return 3 * (a * b * c / 6) / flat


def corners_on_a_grid(t):
    p = spots(t)
    if "$k$" in t:
        a, b = p[1]
        c = int(re.search(r"\(k, (-?\d+)\)", t)[1])
        size = float(re.search(r"area is \$(\d+)\$", t)[1])
        area = lambda k: area_of([(0, 0), (a, b), (k, c)]) - size
        lowest_at = a * c / b
        return bisect(area, lowest_at, 10**5)
    if "whole-number" in t:
        inside = 0
        for x in range(-16, 17):
            for y in range(-16, 17):
                inside += all((v - s) * (x - r) - (u - r) * (y - s) < 0 for (r, s), (u, v) in zip(p, p[1:] + p[:1]))
        return inside
    # Triangles from the first corner
    return sum(F(abs((u - p[0][0]) * (s - p[0][1]) - (r - p[0][0]) * (v - p[0][1])), 2) for (u, v), (r, s) in zip(p[1:], p[2:]))


def circles_that_touch(t):
    n = floats(t)
    if "Three circles" in t:
        x, y, z = n
        return area_of(triangle(x + y, y + z, x + z))
    a, b = n[:2]
    # Two circles on the table that touch: how far apart they stand
    apart = lambda r, s: bisect(lambda d: dist((0, r), (d, s)) - r - s, 0, 10**5)
    if "table" in t:
        if "How far apart" in t:
            return apart(a, b)
        if "other large circle" in t:
            return bisect(lambda other: apart(a, b) + apart(b, other) - apart(a, other), b, 10**5)
        return bisect(lambda r: apart(a, r) + apart(r, b) - apart(a, b), 1e-9, min(a, b))
    # Centres on a line at -b and a. The fourth circle's centre is r + a, r + b and R - r away from them.
    big = a + b

    def missing(r):
        x = ((r + a) ** 2 - (r + b) ** 2 - b * b + a * a) / (2 * (a + b))
        # From the first two distances: centre (x, y) with (x + b)² + y² = (r + a)²
        squared = (r + a) ** 2 - (x + b) ** 2
        return x * x + squared - (big - r) ** 2

    return bisect(missing, 1e-9, big)


def the_shortest_way(t):
    if "bridge" in t:
        one, two, wide, along = floats(t)
        return lowest(lambda s: hypot(one, s) + wide + hypot(two, along - s), 0, along)
    p, q = spots(t)
    if "$y$-axis" in t:

        def rest(y):
            return hypot(p[0], p[1] - y) + lowest(lambda x: hypot(x, y) + dist((x, 0), q), 0, 200)

        return lowest(rest, 0, 200)
    way = lambda x: dist(p, (x, 0)) + dist((x, 0), q)
    if "How long" in t:
        return lowest(way, -200, 200)
    # Going in and coming out at the same angle
    return bisect(lambda x: (x - p[0]) / dist(p, (x, 0)) - (q[0] - x) / dist((x, 0), q), p[0], q[0])


def lines_from_the_corners(t):
    ratios = [(int(x), int(y)) for x, y in re.findall(r"= (\d+) : (\d+)", t)]
    a, b, c = (F(0), F(0)), (F(12), F(0)), (F(5), F(7))
    d = between(b, c, F(ratios[0][0], sum(ratios[0])))
    if "small triangle" in t:
        e, f = between(c, a, F(ratios[1][0], sum(ratios[1]))), between(a, b, F(ratios[2][0], sum(ratios[2])))
        corners = [meet(a, d, b, e), meet(b, e, c, f), meet(c, f, a, d)]
        return exact_area(corners) / exact_area([a, b, c])
    e = between(a, c, F(ratios[1][0], sum(ratios[1])))
    p = meet(a, d, b, e)
    if "$FB$" in t:
        f = meet(c, p, a, b)
        return f[0] / (b[0] - f[0])
    if "$PD$" in t:
        return p[0] / (d[0] - p[0])
    whole = nums(t)[-1]
    return whole * exact_area([a, b, p]) / exact_area([a, b, c])


def exact_area(corners):
    return abs(sum(x * v - u * y for (x, y), (u, v) in zip(corners, corners[1:] + corners[:1]))) / F(2)


def the_largest_area(t):
    n = floats(t)
    if "farmer" in t:
        across = 2 + (n[1] if "inside the field" in t else 0)
        return -lowest(lambda x: -x * (n[0] - across * x), 0, n[0] / across)
    if "wire" in t:
        around, times = n
        both = lambda s: s * s + times * ((around - 4 * s) / (2 * (times + 1))) ** 2
        if "went into the square" in t:
            # At the lowest point it's equally high a little to the left and a little to the right
            return 4 * bisect(lambda s: both(s + 1) - both(s - 1), 0, around / 4)
        return lowest(both, 0, around / 4)
    if "base of" in t:
        base, high = n[:2]
        return -lowest(lambda y: -y * base * (1 - y / high), 0, high)
    x, y = spots(t)[0]
    # The line meets the x-axis at x + s
    return lowest(lambda s: (x + s) * (y + y * x / s) / 2, 1e-6, 1000)


# ---------- Levels 8 to 10 ----------


def squares_on_a_grid(t):
    m, n = (int(x) for x in nums(t)[:2])
    if "dots" in t:
        # A square is a corner and a step (p, q). Turn the step for the other corners.
        found = 0
        for p in range(1, max(m, n)):
            for q in range(max(m, n)):
                corners = [(0, 0), (p, q), (p - q, q + p), (-q, p)]
                wide = max(x for x, _ in corners) - min(x for x, _ in corners)
                tall = max(y for _, y in corners) - min(y for _, y in corners)
                found += max(0, n - wide) * max(0, m - tall)
        return found
    shapes = [(w, h) for x in range(n) for y in range(m) for w in range(1, n - x + 1) for h in range(1, m - y + 1)]
    return sum((w == h) != ("not squares" in t) for w, h in shapes)


def _on_one_circle(sides):
    """Corners of a shape with these sides, all on one circle that has its centre inside"""
    turned = lambda r: sum(2 * degrees(asin_safe(s / (2 * r))) for s in sides)
    r = bisect(lambda r: 360 - turned(r), max(sides) / 2, 10**4)
    corners, at = [], 0.0
    for side in sides:
        corners.append(around_center(r, at))
        at += 2 * degrees(asin_safe(side / (2 * r)))
    return corners


def asin_safe(x):
    return atan2(x, sqrt(max(0.0, 1 - x * x)))


def four_points_on_a_circle(t):
    n = floats(t)
    if "cross at a right angle" in t:
        ab, cd = n
        # The parts of the circle over AB and CD are together half of it
        return bisect(lambda r: 90 - degrees(asin_safe(min(1, ab / (2 * r)))) - degrees(asin_safe(min(1, cd / (2 * r)))), max(ab, cd) / 2, 10**4)
    if "How long is $BD$" in t:
        ab, bc, cd, da, ac = n
        b = triangle(ac, bc, ab)[0]
        d = triangle(ac, cd, da)[0]
        return dist(b, (d[0], -d[1]))
    # With a side through the centre, the search ends a hair away from the exact radius
    corners = _on_one_circle(n)
    return float(round(4 * area_of(corners), 3)) / 4


def medians_and_heights(t):
    n = floats(t)
    if "$AB^2$" in t:
        a, b = n

        def crossing(c):
            p, q, r = triangle(a, b, c)
            m, k = between(q, r, 0.5), between(p, r, 0.5)
            return angle(p, meet(p, m, q, k), q) - 90

        return bisect(crossing, abs(a - b) + 1e-9, a + b - 1e-9) ** 2
    if "heights" in t:
        # Sides are 2 area / height. Find the area that makes it a real triangle.
        def missing(size):
            sides = [2 * size / h for h in n]
            half = sum(sides) / 2
            return sqrt(half * (half - sides[0]) * (half - sides[1]) * (half - sides[2])) - size

        return bisect(missing, 1e-6, 10**7)
    # Two thirds of each middle line, moved together, make a triangle with a third of the area
    return 3 * area_of(triangle(*(2 * x / 3 for x in n)))


def folded_paper(t):
    n = floats(t)
    if "$ABCD$" in t:
        ab, bc = n
        # A at the start, B below it. D lands on BC, as far from A as before.
        landed = (bisect(lambda x: hypot(x, ab) - bc, 0, bc), ab)
        return bisect(lambda f: dist((bc, f), landed) - f, 0, ab)
    long, wide = n
    if "double" in t:
        # The edge of the folded half crosses the other long side equally far from both ends of the fold
        x = bisect(lambda x: hypot(long - x, wide) - x, 0, long)
        return x * wide / 2
    if "ends of the fold" in t:
        x = bisect(lambda x: x - hypot(long - x, wide), 0, long)
        return min(x, long - x)
    # The fold runs through the points equally far from both corners
    same = lambda y: bisect(lambda x: dist((x, y), (0, 0)) - dist((x, y), (long, wide)), -10**4, 10**4)
    return dist((same(0.0), 0.0), (same(wide), wide))


def balls_and_cones(t):
    n = floats(t)
    if "cut off" in t:
        low, high = n
        # The ball is as high as the cut cone, and it has to touch the side
        tall = bisect(lambda h: far_from_line((0, h / 2), (low, 0), (high, h)) - h / 2, 1e-6, 10**4)
        if "How high" in t:
            return tall
        if "outside" in t:
            side = dist((low, 0), (high, tall))
            # The slanted side in thin rings, from the bottom up
            return low * low + high * high + total(lambda x: 2 * (low + (high - low) * x / side), 0, side)
        return total(lambda y: (low + (high - low) * y / tall) ** 2, 0, tall)
    tall, r = n
    if "inside it" in t:
        return bisect(lambda x: far_from_line((0, x), (r, 0), (0, tall)) - x, 0, tall)
    return bisect(lambda x: hypot(r, tall - x) - x, tall / 2, 10**5)


def distances_to_a_point(t):
    n = floats(t)
    if "rectangle" in t:
        pa, pb, pc = n
        # Put P as far from AB as you like: the last distance is always the same
        y = min(pa, pb) / 2
        x, a = sqrt(pa * pa - y * y), sqrt(pb * pb - y * y)
        return x * x + pc * pc - a * a
    if "equally long" in t:
        size = lambda s: s * s * sqrt(3) / 4 - s * sum(n) / 2
        side = bisect(size, 1, 10**4)
        return side * side / 4
    pa, pb, pc = (int(x) for x in n)
    found = set()
    for side in range(1, 200):
        x, y = F(pa - pb + side * side, 2 * side), F(pb - pc + side * side, 2 * side)
        if 0 < x < side and 0 < y < side and x * x + y * y == pa:
            found.add(side * side)
    assert len(found) == 1
    return found.pop()
