# api/app/recipes/geometry_easy.py
"""Geometry recipes that start at levels 1 to 4. The answer is always one number: lengths and areas with pi or a
root in them ask for the number in front of it."""

from fractions import Fraction as F

from app.recipes import drawings_easy as draw
from app.recipes import drawings_middle as draw_more
from app.recipes.base import RIGHT_TRIANGLES, recipe, redraw

# Right triangles with whole-number sides that are easy to picture, smallest side first
SMALL = [sides for sides in RIGHT_TRIANGLES if sides[2] <= 100]
MEDIUM = [sides for sides in RIGHT_TRIANGLES if sides[2] <= 200]


def deg(size) -> str:
    return rf"${size}^\circ$"


def point(x, y) -> str:
    return f"$({x}, {y})$"


def straight(up: int, start: int) -> str:
    """The line y = up x + start, written the usual way."""
    slope = {1: "", -1: "-"}.get(up, str(up))
    return f"$y = {slope}x {'-' if start < 0 else '+'} {abs(start)}$" if start else f"$y = {slope}x$"


# ---------- Levels 1 to 4 ----------


@recipe("angles_at_a_point", "Geometry", 1, 3, seconds=(60, 75, 110))
@redraw
def angles_at_a_point(rng, step):
    if step == 0:
        a, b = rng.randint(15, 100), rng.randint(15, 100)
        if a + b > 165:
            return None
        return f"Three angles lie next to each other on a straight line. Two of them are {deg(a)} and {deg(b)}. How many degrees is the third one?", 180 - a - b, draw.angles_side_by_side([a, 180 - a - b, b], [draw.deg(a), "?", draw.deg(b)], asked=1)
    if step == 1:
        a, b, c = (rng.randint(35, 130) for _ in range(3))
        if a + b + c > 340:
            return None
        return f"Four angles meet at one point and fill a full turn. Three of them are {deg(a)}, {deg(b)} and {deg(c)}. How many degrees is the fourth one?", 360 - a - b - c, draw.angles_side_by_side([a, b, c, 360 - a - b - c], [draw.deg(a), draw.deg(b), draw.deg(c), "?"], asked=3)
    x, a, c = rng.randint(5, 25), rng.randint(2, 6), rng.randint(1, 5)
    b = rng.randint(-20, 40)
    d = 180 - (a + c) * x - b
    if b == 0 or d == 0 or a * x + b < 10 or c * x + d < 10 or a * x + b == c * x + d:
        return None
    one, two = (f"({'' if n == 1 else n}x {'-' if m < 0 else '+'} {abs(m)})" for n, m in ((a, b), (c, d)))
    return (
        f"Two angles lie next to each other on a straight line. They are ${one}^\\circ$ and ${two}^\\circ$. How many degrees is the larger one?",
        max(a * x + b, c * x + d),
        draw.angles_side_by_side([a * x + b, c * x + d], [draw.deg(one), draw.deg(two)]),
    )


@recipe("side_and_perimeter", "Geometry", 1, 3, seconds=(65, 100, 120))
@redraw
def side_and_perimeter(rng, step):
    a, b = rng.randint(3, 60), rng.randint(3, 60)
    if a == b:
        return None
    if step == 0:
        return f"A rectangle has a perimeter of ${2 * (a + b)}$ cm, and one of its sides is ${a}$ cm long. How long is the side next to it, in cm?", b, draw.rectangle(a, b, draw.cm(a), "?")
    if step == 1:
        if (a + b) % 2:
            return None
        return f"A rectangle is ${a}$ cm long and ${b}$ cm wide. A square has the same perimeter. What is the area of the square in cm²?", ((a + b) // 2) ** 2, draw.rectangle(a, b, draw.cm(a), draw.cm(b), square=True)
    times, wide = rng.randint(2, 7), rng.randint(2, 30)
    return f"A rectangle is ${times}$ times as long as it is wide. Its perimeter is ${2 * (times + 1) * wide}$ cm. What is its area in cm²?", times * wide * wide


@recipe("triangle_height", "Geometry", 1, 3, seconds=(75, 80, 130))
@redraw
def triangle_height(rng, step):
    base, height = rng.randint(3, 40), rng.randint(3, 40)
    if step == 0:
        return f"A triangle has a base of ${base}$ cm and a height of ${height}$ cm. What is its area in cm²?", F(base * height, 2), draw.triangle_with_height(base, height, draw.cm(height))
    if step == 1:
        if base * height % 2:
            return None
        return f"A triangle has an area of ${base * height // 2}$ cm² and a base of ${base}$ cm. How high is it above that base, in cm?", height, draw.triangle_with_height(base, height, "?")
    a, b, c = rng.choice(MEDIUM)
    if rng.random() < 0.5:
        a, b = b, a
    return f"The two shorter sides of a right triangle are ${a}$ cm and ${b}$ cm long, and the longest side is ${c}$ cm. How far is the corner with the right angle from the longest side, in cm?", F(a * b, c), draw.right_triangle_with_height(a, b, c)


@recipe("slanted_shapes", "Geometry", 1, 3, seconds=(100, 110, 120))
@redraw
def slanted_shapes(rng, step):
    a, b, h = rng.randint(4, 40), rng.randint(3, 40), rng.randint(3, 30)
    if step == 0:
        if h >= b:
            return None
        return f"A parallelogram has sides of ${a}$ cm and ${b}$ cm. The two sides of ${a}$ cm are ${h}$ cm apart. What is its area in cm²?", a * h, draw.parallelogram(a, b, h)
    if a == b:
        return None
    if step == 1:
        return f"A trapezium has parallel sides of ${a}$ cm and ${b}$ cm, and they are ${h}$ cm apart. What is its area in cm²?", F((a + b) * h, 2), draw.trapezium(a, b, h, draw.cm(b))
    if (a + b) * h % 2:
        return None
    return f"A trapezium has an area of ${(a + b) * h // 2}$ cm². Its parallel sides are ${h}$ cm apart, and one of them is ${a}$ cm long. How long is the other one, in cm?", b, draw.trapezium(a, b, h, "?")


@recipe("polygon_angles", "Geometry", 1, 4, seconds=(70, 80, 140, 140))
@redraw
def polygon_angles(rng, step):
    if step < 2:
        name, sides = [("quadrilateral", 4), ("pentagon", 5)][step]
        known = [rng.randint(60, 140) for _ in range(sides - 1)]
        last = 180 * (sides - 2) - sum(known)
        if not 40 <= last <= 160 or (drawing := draw.many_sides(known, last)) is None:
            return None
        listed = ", ".join(deg(angle) for angle in known[:-1])
        return f"{'Three' if sides == 4 else 'Four'} angles of a {name} are {listed} and {deg(known[-1])}. How many degrees is the last one?", last, drawing
    sides = rng.randint(6, 20)
    total = 180 * (sides - 2)
    if step == 2:
        same = rng.randint(total // sides - 5, total // sides + 8)
        one = total - (sides - 1) * same
        if not 30 <= one <= 170 or same >= 180 or one == same:
            return None
        return f"A polygon has ${sides}$ sides. One of its angles is {deg(one)}, and all its other angles are equal. How many degrees is each of the others?", same
    last = rng.randint(20, 170)
    return f"In a polygon, every angle is smaller than {deg(180)}. All its angles except one add up to {deg(total - last)}. How many degrees is the last angle?", last


@recipe("circle_size", "Geometry", 1, 3, seconds=(75, 95, 100))
@redraw
def circle_size(rng, step):
    r = rng.randint(3, 99)
    if step == 0:
        if rng.random() < 0.5:
            return f"A circle has a radius of ${r}$ cm. Its edge is $k\\pi$ cm long. What is $k$?", 2 * r, draw.circle(r)
        r = rng.randint(3, 40)
        return f"A circle has a radius of ${r}$ cm. Its area is $k\\pi$ cm². What is $k$?", r * r, draw.circle(r)
    if step == 1:
        across = rng.randint(5, 62)
        if rng.random() < 0.5:
            return f"The edge of a circle is ${across}\\pi$ cm long. Its area is $k\\pi$ cm². What is $k$?", F(across * across, 4)
        r = rng.randint(3, 40)
        return f"A circle has an area of ${r * r}\\pi$ cm². Its edge is $k\\pi$ cm long. What is $k$?", 2 * r
    small, wide = rng.randint(2, 30), rng.randint(1, 12)
    return f"A round pond has a radius of ${small}$ m. A path of ${wide}$ m wide goes all the way around it. The area of the path is $k\\pi$ m². What is $k$?", (small + wide) ** 2 - small**2, draw.pond(small, wide)


@recipe("block_and_tank", "Geometry", 1, 3, seconds=(85, 120, 100))
@redraw
def block_and_tank(rng, step):
    a, b, c = rng.randint(3, 20), rng.randint(3, 20), rng.randint(2, 15)
    if step == 0:
        return f"A solid block is ${a}$ cm long, ${b}$ cm wide and ${c}$ cm high. What is its volume in cm³?", a * b * c, draw.block(a, b, c)
    if step == 1:
        return f"A closed box is ${a}$ cm long, ${b}$ cm wide and ${c}$ cm high. What is the area of all its sides together, with the top and the bottom, in cm²?", 2 * (a * b + b * c + a * c), draw.block(a, b, c)
    long, wide, litres = 5 * rng.randint(4, 20), 5 * rng.randint(3, 12), rng.randint(2, 90)
    deep = F(1000 * litres, long * wide)
    if 100 % deep.denominator or not 2 <= deep <= 80:
        return None
    return f"A fish tank is ${long}$ cm long and ${wide}$ cm wide. You pour in ${litres}$ litres of water. How deep is the water in cm? One litre is $1000$ cm³.", deep, draw.tank(long, wide, float(deep))


@recipe("moving_points", "Geometry", 1, 3, seconds=(80, 90, 120))
@redraw
def moving_points(rng, step):
    x, y, p, q = (rng.randint(-12, 12) for _ in range(4))
    # A point on the mirror, or on the point it turns around, doesn't move at all
    if 0 in (x, y, p, q) or x == p or y == q:
        return None
    if step == 0:
        right, down = rng.randint(2, 20), rng.randint(2, 20)
        return f"The point {point(x, y)} moves ${right}$ to the right and then ${down}$ down. What do you get when you add its two new coordinates?", x + right + y - down, draw.moved(f"({x}, {y})", right, down)
    first = rng.random() < 0.5
    asked = "first" if first else "second"
    if step == 1:
        # A mirror through (p, q), standing up or lying down
        if first:
            return f"The point {point(x, y)} is reflected in the line $x = {p}$. What is the first coordinate of its mirror image?", 2 * p - x, draw.mirrored(f"({x}, {y})", f"x = {p}", True, 1 if x > p else -1)
        return f"The point {point(x, y)} is reflected in the line $y = {q}$. What is the second coordinate of its mirror image?", 2 * q - y, draw.mirrored(f"({x}, {y})", f"y = {q}", False, 1 if y > q else -1)
    return f"The point {point(x, y)} makes a quarter turn around the point {point(p, q)}, against the direction of a clock's hands. What is the {asked} coordinate of the point where it ends?", p + q - y if first else q - p + x, draw.quarter_turn(f"({x}, {y})", f"({p}, {q})", x - p, y - q)


@recipe("equal_sides", "Geometry", 1, 3, seconds=(75, 85, 110))
@redraw
def equal_sides(rng, step):
    top = 2 * rng.randint(8, 80)
    if step == 0:
        if rng.random() < 0.5:
            return f"In triangle $ABC$, the sides $AB$ and $AC$ are equally long, and the angle at $A$ is {deg(top)}. How many degrees is the angle at $B$?", 90 - top // 2, draw.equal_sides(top, "A", draw.deg(top), "B")
        low = rng.randint(12, 84)
        return f"In triangle $ABC$, the sides $AB$ and $AC$ are equally long, and the angle at $B$ is {deg(low)}. How many degrees is the angle at $A$?", 180 - 2 * low, draw.equal_sides(180 - 2 * low, "B", draw.deg(low), "A")
    if step == 1:
        if rng.random() < 0.5:
            return f"In triangle $ABC$, the sides $AB$ and $AC$ are equally long, and the angle at $A$ is {deg(top)}. The side $BC$ is made longer past $C$, to a point $D$. How many degrees is angle $ACD$?", 90 + top // 2, draw.equal_sides(top, "A", draw.deg(top), "D")
        outside = rng.randint(95, 170)
        return f"In triangle $ABC$, the sides $AB$ and $AC$ are equally long. The side $BC$ is made longer past $C$, to a point $D$, and angle $ACD$ is {deg(outside)}. How many degrees is the angle at $A$?", 2 * outside - 180, draw.equal_sides(2 * outside - 180, "D", draw.deg(outside), "A")
    if rng.random() < 0.6:
        low = rng.randint(12, 88)
        return f"In triangle $ABC$, the sides $AB$ and $AC$ are equally long, and the angle at $A$ is {deg(180 - 2 * low)}. The line that cuts the angle at $B$ in half meets $AC$ at $D$. How many degrees is angle $BDC$?", 180 - F(3 * low, 2), draw.equal_sides_halved(low)
    low = rng.randint(61, 89)
    start = "In triangle $ABC$, the sides $AB$ and $AC$ are equally long. Point $D$ lies on side $AC$ so that $BD$ is as long as $BC$."
    if rng.random() < 0.5:
        return f"{start} The angle at $A$ is {deg(180 - 2 * low)}. How many degrees is angle $ABD$?", 3 * low - 180, draw.equal_sides_inside(low, "A", draw.deg(180 - 2 * low))
    return f"{start} Angle $ABD$ is {deg(3 * low - 180)}. How many degrees is the angle at $A$?", 180 - 2 * low, draw.equal_sides_inside(low, "ABD", draw.deg(3 * low - 180))


@recipe("parallel_lines", "Geometry", 1, 3, seconds=(60, 85, 110))
@redraw
def parallel_lines(rng, step):
    a, b = rng.randint(15, 80), rng.randint(15, 80)
    if step == 0:
        a = rng.choice([n for n in range(20, 161) if n != 90])
        same = rng.random() < 0.5
        where = "on the same side of the third line" if same else "on opposite sides of the third line"
        return (
            f"A third line crosses two parallel lines. The two marked angles lie between the parallel lines, {where}. One of them is {deg(a)}. How many degrees is the other one?",
            180 - a if same else a,
            draw.crossed_lines(a, draw.deg(a), "?", same),
        )
    lines = "The lines $AB$ and $CD$ are parallel and run the same way, from left to right. Point $E$ lies between them."
    if step == 1:
        return f"{lines} Angle $BAE$ is {deg(a)} and angle $DCE$ is {deg(b)}. How many degrees is angle $AEC$?", a + b, draw.between_parallels(a, b)
    x, n, m = rng.randint(6, 24), rng.randint(2, 5), rng.randint(1, 5)
    plus = rng.randint(3, 30)
    rest = 180 - (n + m) * x - plus
    big, small = n * x + plus, m * x + rest
    if rest <= 0 or min(big, small) < 20 or big == small:
        return None
    one, two = f"({n}x + {plus})", f"({'' if m == 1 else m}x + {rest})"
    return (
        f"A third line crosses two parallel lines. The two marked angles lie between the parallel lines, on the same side of the third line. They are ${one}^\\circ$ and ${two}^\\circ$. How many degrees is the smaller one?",
        min(big, small),
        draw.crossed_lines(big, draw.deg(one), draw.deg(two)),
    )


# ---------- Levels 2 to 5 ----------


@recipe("painted_block", "Geometry", 2, 5, seconds=(100, 120, 130, 150))
@redraw
def painted_block(rng, step):
    a, b, c = (rng.randint(3, 12) for _ in range(3))
    # The first three questions don't say which side is which, so the longest one lies in front
    drawing = draw_more.painted_block(*(sorted((a, b, c), reverse=True) if step < 3 else (a, b, c)))
    start = f"A wooden block of ${a}$ cm by ${b}$ cm by ${c}$ cm is painted on the outside and then cut into cubes of $1$ cm."
    x, y, z = a - 2, b - 2, c - 2
    if step == 0:
        return f"{start} How many cubes have no paint on them at all?", x * y * z, drawing
    if step == 1:
        return f"{start} How many cubes have paint on exactly two of their sides?", 4 * (x + y + z), drawing
    if step == 2:
        return f"{start} How many cubes have paint on exactly one of their sides?", 2 * (x * y + y * z + x * z), drawing
    return (
        f"A wooden block is ${a}$ cm long, ${b}$ cm wide and ${c}$ cm high. The top and the four upright sides are painted, but not the bottom. "
        "Then it's cut into cubes of $1$ cm. How many cubes have paint on exactly one of their sides?",
        x * y + 2 * (x + y) * (c - 1),
        drawing,
    )


@recipe("points_between", "Geometry", 2, 5, seconds=(75, 110, 100, 130))
@redraw
def points_between(rng, step):
    x, y, u, v = (rng.randint(-15, 15) for _ in range(4))
    if (x, y) == (u, v):
        return None
    if step == 0:
        return f"$M$ is the middle of the line from {point(x, y)} to {point(u, v)}. What do you get when you add the two coordinates of $M$?", F(x + u + y + v, 2), draw_more.line_with_ends(u - x, v - y, f"({x}, {y})", f"({u}, {v})", "M")
    if step == 1:
        a, b, c = rng.choice(SMALL[:20])
        a, b = rng.choice([(a, b), (b, a)])
        u, v = x + rng.choice([-a, a]), y + rng.choice([-b, b])
        return f"How far is the point {point(x, y)} from the point {point(u, v)}?", c, draw_more.line_with_ends(u - x, v - y, f"({x}, {y})", f"({u}, {v})")
    if step == 2:
        p, q = rng.randint(-15, 15), rng.randint(-15, 15)
        if (u - x) * (q - y) == (p - x) * (v - y):
            return None
        first = rng.random() < 0.5
        return (
            f"$ABCD$ is a parallelogram, with its corners in this order. $A$ is {point(x, y)}, $B$ is {point(u, v)} and $C$ is {point(p, q)}. What is the {'first' if first else 'second'} coordinate of $D$?",
            x + p - u if first else y + q - v,
            draw_more.parallelogram_with_names((u - x, v - y), (p - u, q - v)),
        )
    m, n = rng.sample(range(1, 8), 2)
    return f"Point $P$ lies on the line from $A({x}, {y})$ to $B({u}, {v})$, and $AP : PB = {m} : {n}$. What do you get when you add the two coordinates of $P$?", F(n * (x + y) + m * (u + v), m + n), draw_more.cut_line(u - x, v - y, f"A({x}, {y})", f"B({u}, {v})", "P", m, n)


@recipe("across_the_shape", "Geometry", 2, 5, seconds=(100, 120, 130, 140))
@redraw
def across_the_shape(rng, step):
    a, b, c = rng.choice(SMALL)
    if step == 0:
        if rng.random() < 0.4:
            return f"A rectangle is ${b}$ cm long and ${a}$ cm wide. How far is it from one corner to the opposite corner, in cm?", c, draw_more.rectangle_corner_to_corner((b, a, c), (0, 1), 2)
        a, b = rng.choice([(a, b), (b, a)])
        return f"One side of a rectangle is ${a}$ cm long. It is ${c}$ cm from one corner to the opposite corner. How long is the side next to it, in cm?", b, draw_more.rectangle_corner_to_corner((a, b, c), (0, 2), 1)
    if step == 1:
        if rng.random() < 0.6:
            a, b = rng.choice([(a, b), (b, a)])
            return f"All four sides of a shape are ${c}$ cm long. The line between two of its opposite corners is ${2 * a}$ cm long. How long is the line between the other two, in cm?", 2 * b, draw_more.four_equal_sides(a, b, c, False)
        return f"All four sides of a shape are equally long. The lines between its opposite corners are ${2 * a}$ cm and ${2 * b}$ cm long. What is its perimeter in cm?", 4 * c, draw_more.four_equal_sides(a, b, c, True)
    a, b = rng.choice([(a, b), (b, a)])
    if step == 2:
        return f"Two sides of a triangle are ${c}$ cm long, and the third side is ${2 * a}$ cm. What is its area in cm²?", a * b, draw_more.two_equal_sides(2 * a, c, b)
    top = rng.randint(2, 40)
    return f"A trapezium has parallel sides of ${top}$ cm and ${top + 2 * a}$ cm. Its other two sides are both ${c}$ cm long. What is its area in cm²?", (top + a) * b, draw_more.even_trapezium(top, top + 2 * a, c, b)


# ---------- Levels 3 to 6 ----------


@recipe("pie_slices", "Geometry", 3, 6, seconds=(90, 110, 120, 200))
@redraw
def pie_slices(rng, step):
    r, angle = rng.randint(3, 60), 5 * rng.randint(4, 65)
    if angle in (180, 360):
        return None
    edge, area = F(2 * r * angle, 360), F(r * r * angle, 360)
    if step == 0:
        if 4 % edge.denominator:
            return None
        return f"A slice of a round pizza has a radius of ${r}$ cm and an angle of {deg(angle)} at the tip. Its curved edge is $k\\pi$ cm long. What is $k$?", edge, draw_more.pizza_slice(angle, draw.deg(angle), draw.cm(r))
    if step == 1:
        if 4 % area.denominator:
            return None
        return f"A slice of a round pizza has a radius of ${r}$ cm and an angle of {deg(angle)} at the tip. Its area is $k\\pi$ cm². What is $k$?", area, draw_more.pizza_slice(angle, draw.deg(angle), draw.cm(r))
    if step == 2:
        if edge.denominator > 1 or area.denominator > 1:
            return None
        return f"A slice of a round pizza has an area of ${area}\\pi$ cm², and its curved edge is ${edge}\\pi$ cm long. How many degrees is the angle at its tip?", angle, draw_more.pizza_slice(angle, "?", edge=f"{edge}π cm", area=f"{area}π cm²")
    a, b, c, share = rng.choice([(3, 4, 5, "216"), (4, 3, 5, "288"), (7, 24, 25, "100.8"), (24, 7, 25, "345.6")])
    size = rng.randint(1, 40 if c == 5 else 16)
    a, b, c = size * a, size * b, size * c
    start = f"A slice is cut out of round paper with a radius of ${c}$ cm. Its angle at the tip is {deg(share)}. You bend it until its straight edges meet, so it becomes a cone."
    if a * a * b > 9000 or rng.random() < 0.3:
        return f"{start} How high is the cone, in cm?", b, draw_more.slice_and_cone(c, float(share), draw.deg(share), True)
    return f"{start} The volume of the cone is $k\\pi$ cm³. What is $k$?", F(a * a * b, 3), draw_more.slice_and_cone(c, float(share), draw.deg(share), False)


@recipe("third_side", "Geometry", 3, 5, seconds=(90, 150, 180))
@redraw
def third_side(rng, step):
    a, b = sorted(rng.sample(range(3, 40), 2))
    if step == 0:
        return f"Two sides of a triangle are ${a}$ cm and ${b}$ cm long. The length of the third side is a whole number of centimetres. How many different lengths can it have?", 2 * a - 1, draw_more.third_side(a, b)
    if step == 1:
        around = rng.randint(12, 150)
        # The two equal sides are longer than a quarter of the perimeter and shorter than half of it
        return f"A triangle has at least two equal sides, and all its sides are whole numbers of centimetres. Its perimeter is ${around}$ cm. How many different triangles like that are there?", (around - 1) // 2 - around // 4
    a, b = sorted(rng.sample(range(4, 30), 2))
    wide = [c for c in range(b - a + 1, a + b) if c * c > a * a + b * b or b * b > a * a + c * c]
    return f"Two sides of a triangle are ${a}$ cm and ${b}$ cm long. The length of the third side is a whole number of centimetres, and one of the angles is larger than {deg(90)}. How many different lengths can the third side have?", len(wide)


# ---------- Levels 4 to 7 ----------


@recipe("angles_in_a_circle", "Geometry", 4, 7, seconds=(75, 110, 120, 120))
@redraw
def angles_in_a_circle(rng, step):
    if step == 0:
        a = rng.randint(15, 85)
        start = "Points $A$, $B$ and $C$ lie on a circle with its centre at $O$. Point $C$ is on the longer part of the circle between $A$ and $B$."
        if rng.random() < 0.5:
            return f"{start} Angle $ACB$ is {deg(a)}. How many degrees is angle $AOB$?", 2 * a
        return f"{start} Angle $AOB$ is {deg(2 * a)}. How many degrees is angle $OAB$?", 90 - a
    if step == 1:
        x, n, m, plus = rng.randint(6, 24), rng.randint(2, 5), rng.randint(1, 5), rng.randint(3, 30)
        rest = 180 - (n + m) * x - plus
        one, two = n * x + plus, m * x + rest
        if rest <= 0 or min(one, two) < 35 or one == two:
            return None
        return f"The corners of $ABCD$ lie on a circle, in this order. The angle at $A$ is $({n}x + {plus})^\\circ$ and the angle at $C$ is $({'' if m == 1 else m}x + {rest})^\\circ$. How many degrees is the angle at $A$?", one
    if step == 2:
        t = 2 * rng.randint(8, 80)
        start = "From a point $P$ outside a circle, two lines touch the circle, at $A$ and at $B$. Point $C$ is on the longer part of the circle between $A$ and $B$."
        if rng.random() < 0.5:
            return f"{start} Angle $APB$ is {deg(t)}. How many degrees is angle $ACB$?", 90 - t // 2
        c = rng.randint(20, 80)
        return f"{start} Angle $ACB$ is {deg(c)}. How many degrees is angle $APB$?", 180 - 2 * c
    near, far = rng.randint(20, 90), rng.randint(30, 150)
    if far <= near + 15 or (near + far) % 2:
        return None
    if rng.random() < 0.5:
        return f"$A$, $C$, $B$ and $D$ lie on a circle in this order, and the lines $AB$ and $CD$ cross at $P$ inside it. The part of the circle from $A$ to $C$ is {deg(near)}, and the part from $B$ to $D$ is {deg(far)}. How many degrees is angle $APC$?", (near + far) // 2
    return f"From a point $P$ outside a circle, one line meets the circle at $A$ and then at $B$, and another line meets it at $C$ and then at $D$. The part of the circle from $A$ to $C$ inside angle $P$ is {deg(near)}, and the part from $B$ to $D$ is {deg(far)}. How many degrees is the angle at $P$?", (far - near) // 2


@recipe("round_solids", "Geometry", 4, 7, seconds=(120, 140, 140, 150))
@redraw
def round_solids(rng, step):
    r, h = rng.randint(2, 20), rng.randint(3, 40)
    if step == 0:
        if rng.random() < 0.5:
            return f"A tin has a radius of ${r}$ cm and a height of ${h}$ cm. Its volume is $k\\pi$ cm³. What is $k$?", r * r * h
        return f"A closed tin has a radius of ${r}$ cm and a height of ${h}$ cm. The area of its outside, with the top and the bottom, is $k\\pi$ cm². What is $k$?", 2 * r * (r + h)
    if step == 1:
        a, b, c = rng.choice(SMALL)
        a, b = rng.choice([(a, b), (b, a)])
        kind = rng.randint(1, 3)
        if kind == 1:
            return f"A cone is ${b}$ cm high. From its tip straight down along its side to the edge it's ${c}$ cm. The area of its slanted outside, without the round bottom, is $k\\pi$ cm². What is $k$?", a * c
        if kind == 2:
            return f"A cone is ${b}$ cm high. From its tip straight down along its side to the edge it's ${c}$ cm. The volume of the cone is $k\\pi$ cm³. What is $k$?", F(a * a * b, 3)
        return f"A cone has a radius of ${a}$ cm. From its tip straight down along its side to the edge it's ${c}$ cm. The volume of the cone is $k\\pi$ cm³. What is $k$?", F(a * a * b, 3)
    if step == 2:
        ball, tin = rng.randint(2, 24), rng.randint(2, 24)
        if rng.random() < 0.5:
            tall = rng.randint(3, 60)
            many = F(3 * tin * tin * tall, 4 * ball**3)
            if many.denominator > 1 or many < 2:
                return None
            return f"A solid metal cylinder with a radius of ${tin}$ cm and a height of ${tall}$ cm is melted and made into balls with a radius of ${ball}$ cm. How many balls is that?", many
        high = F(4 * ball**3, 3 * tin * tin)
        if 4 % high.denominator or not 1 <= high <= 200:
            return None
        return f"A metal ball with a radius of ${ball}$ cm is melted and made into a solid cylinder with a radius of ${tin}$ cm. How high is the cylinder, in cm?", high
    q = rng.randint(2, 6)
    p = rng.choice([n for n in range(1, q) if F(n, q).denominator == q])
    size = rng.randint(1, 20)
    return f"A cone-shaped glass stands with its tip down and holds ${size * q**3}$ cm³ when it's full. Now the water in it reaches only $\\frac{{{p}}}{{{q}}}$ of the height. How many cm³ of water are in it?", size * p**3


@recipe("lines_that_cross", "Geometry", 4, 6, seconds=(110, 120, 150))
@redraw
def lines_that_cross(rng, step):
    a, c = rng.randint(1, 6), rng.randint(-6, -1)
    x, y = rng.randint(-8, 8), rng.randint(-10, 10)
    if step == 0:
        return f"The lines {straight(a, y - a * x)} and {straight(c, y - c * x)} cross at one point. What do you get when you add its two coordinates?", x + y
    if step == 1:
        p, q = rng.randint(1, 9), rng.randint(1, 9)
        end = rng.randint(6, 90)
        one, two = ("" if n == 1 else n for n in (p, q))
        area = F(end * end, 2 * p * q)
        if 4 % area.denominator:
            return None
        return f"The line ${one}x + {two}y = {end}$ makes a triangle with the two axes. What is the area of that triangle?", area
    y = rng.randint(2, 15)
    left, right = F(a * x - y, a), F(c * x - y, c)
    area = (right - left) * y / 2
    if 4 % area.denominator:
        return None
    return f"The lines {straight(a, y - a * x)} and {straight(c, y - c * x)} make a triangle with the $x$-axis. What is its area?", area


# Right triangles that share their longest side: two different lines of the same length around one circle
SAME_LONGEST = [(one, two) for one in SMALL for two in SMALL if one[2] == two[2] and one[0] < two[0]]


@recipe("lines_in_a_circle", "Geometry", 4, 7, seconds=(110, 130, 170, 210))
@redraw
def lines_in_a_circle(rng, step):
    a, b, c = rng.choice(SMALL)
    a, b = rng.choice([(a, b), (b, a)])
    if step == 0:
        return f"Points $A$ and $B$ lie on a circle with a radius of ${c}$ cm. The line $AB$ is ${a}$ cm away from the centre. How long is $AB$, in cm?", 2 * b
    if step == 1:
        half, high = rng.randint(4, 40), rng.randint(1, 20)
        radius = F(half * half + high * high, 2 * high)
        if high >= half or 4 % radius.denominator:
            return None
        return f"The top of a doorway is part of a circle. It is ${2 * half}$ cm wide and rises ${high}$ cm in the middle. What is the radius of the circle, in cm?", radius
    if step == 2:
        one, two = rng.choice(SAME_LONGEST)
        (d1, h1), (d2, h2) = (rng.choice([(t[0], t[1]), (t[1], t[0])]) for t in (one, two))
        same = rng.random() < 0.5
        where = "on the same side of the centre" if same else "with the centre between them"
        return f"Two parallel lines cross a circle with a radius of ${one[2]}$ cm, {where}. The parts of them inside the circle are ${2 * h1}$ cm and ${2 * h2}$ cm long. How far apart are the lines, in cm?", abs(d1 - d2) if same else d1 + d2
    pairs = [t for t in SMALL if b in t[:2] and t != tuple(sorted((a, b))) + (c,)]
    if not pairs:
        return None
    other = rng.choice(pairs)
    a2 = other[0] if other[1] == b else other[1]
    return f"Two circles with radii of ${c}$ cm and ${other[2]}$ cm cross at $P$ and $Q$. Their centres are ${a + a2}$ cm apart. How long is the line $PQ$, in cm?", 2 * b


@recipe("special_angles", "Geometry", 4, 7, seconds=(130, 100, 150, 180))
@redraw
def special_angles(rng, step):
    a, b = rng.randint(3, 60), rng.randint(3, 60)
    if step == 0:
        a = rng.randint(3, 100)
        if rng.random() < 0.5:
            return f"All three sides of a triangle are ${a}$ cm long. Its area is $k\\sqrt{{3}}$ cm². What is $k$?", F(a * a, 4)
        return f"A right triangle has an angle of {deg(60)}, and its longest side is ${a}$ cm. Its area is $k\\sqrt{{3}}$ cm². What is $k$?", F(a * a, 8)
    if step == 1:
        angle = rng.choice([30, 150])
        return f"Two sides of a triangle are ${a}$ cm and ${b}$ cm long, and the angle between them is {deg(angle)}. What is the area of the triangle in cm²?", F(a * b, 4)
    if step == 2:
        if rng.random() < 0.5:
            return f"All six sides of a hexagon are ${a}$ cm long, and all its angles are equal. Its area is $k\\sqrt{{3}}$ cm². What is $k$?", F(3 * a * a, 2)
        a = rng.randint(3, 130)
        return f"The six corners of a regular hexagon lie on a circle. The area of the circle is ${a}\\pi$ cm². The area of the hexagon is $k\\sqrt{{3}}$ cm². What is $k$?", F(3 * a, 2)
    if a == b:
        return None
    angle = rng.choice([60, 120])
    return f"Two sides of a triangle are ${a}$ cm and ${b}$ cm long, and the angle between them is {deg(angle)}. A square is drawn on the third side. What is the area of the square in cm²?", a * a + b * b + (a * b if angle == 120 else -a * b)


@recipe("a_square_that_fits", "Geometry", 4, 7, seconds=(100, 150, 180, 220))
@redraw
def a_square_that_fits(rng, step):
    r = rng.randint(3, 76)
    if step == 0:
        if rng.random() < 0.5:
            return f"The four corners of a square lie on a circle with a radius of ${r}$ cm. What is the area of the square in cm²?", 2 * r * r
        return f"The four corners of a square with sides of ${r}$ cm lie on a circle. The area of the circle is $k\\pi$ cm². What is $k$?", F(r * r, 2)
    if step == 1:
        # The square is always 8 parts when the half circle is 5π parts
        part = rng.randint(1, 120)
        start = "A square stands inside a half circle. One side of the square lies on the straight edge, and the other two corners touch the curve."
        if rng.random() < 0.5:
            return f"{start} The square has an area of ${8 * part}$ cm². The area of the half circle is $k\\pi$ cm². What is $k$?", 5 * part
        return f"{start} The half circle has an area of ${5 * part}\\pi$ cm². What is the area of the square in cm²?", 8 * part
    if step == 2:
        a, b = rng.sample(range(2, 50), 2)
        return f"The two shorter sides of a right triangle are ${a}$ cm and ${b}$ cm long. A square inside it shares the corner with the right angle, and its opposite corner lies on the longest side. How long are the sides of the square, in cm?", F(a * b, a + b)
    # The two small triangles next to the square have the same shape, so the square's side times itself is one piece times the other
    m, n = rng.sample(range(1, 9), 2)
    size = rng.randint(1, 8)
    side, one, two = size * m * n, size * m * m, size * n * n
    start = "One side of a square lies on the longest side of a right triangle, and the other two corners of the square touch the two shorter sides."
    if rng.random() < 0.5:
        return f"{start} On the longest side, a piece of ${one}$ cm is left on one end of the square and a piece of ${two}$ cm on the other end. How long are the sides of the square, in cm?", side
    return f"{start} The sides of the square are ${side}$ cm long. On the longest side, a piece of ${one}$ cm is left on one end of the square. How long is the longest side of the triangle, in cm?", one + side + two
