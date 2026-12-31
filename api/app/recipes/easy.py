# api/app/recipes/easy.py
"""Recipes that start at levels 1 to 3: the maths most people meet by the age of 15."""

from fractions import Fraction
from math import gcd

from app.recipes import drawings_easy as draw
from app.recipes import drawings_middle as draw_more
from app.recipes.base import RIGHT_TRIANGLES, coprime_pair, frac, listed, poly, proper_fraction, recipe


@recipe("percent_of", "Numbers", 1, 2, seconds=(70, 85))
def percent_of(rng, step):
    percent = 5 * rng.randint(1, 19) if step == 0 else rng.randint(2, 99)
    whole = 20 * rng.randint(2, 30) if step == 0 else 50 * rng.randint(2, 12)
    return rf"What is ${percent}\%$ of ${whole}$?", Fraction(percent * whole, 100)


@recipe("linear_equation", "Algebra", 1, 3, seconds=(70, 90, 100))
def linear_equation(rng, step):
    if step == 0:
        a, x, b = rng.randint(2, 12), rng.randint(2, 20), rng.randint(1, 40)
        return f"Solve ${a}x + {b} = {a * x + b}$. What is $x$?", x
    a, c = rng.sample(range(2, 16), 2)
    if step == 1:
        x, b = rng.randint(-9, 15), rng.randint(1, 40)
        return f"Solve ${poly([a, b])} = {poly([c, a * x + b - c * x])}$. What is $x$?", x
    b, d = rng.randint(1, 12), rng.randint(1, 12)
    return f"Solve ${a}(x + {b}) = {c}(x - {d})$. What is $x$?", Fraction(-c * d - a * b, a - c)


@recipe("order_of_operations", "Numbers", 1, 2, seconds=(60, 75))
def order_of_operations(rng, step):
    b, c, d = rng.randint(3, 12), rng.randint(3, 12), rng.randint(2, 30)
    if step == 0:
        a = rng.randint(2, 60)
        return rf"What is ${a} + {b} \times {c} - {d}$?", a + b * c - d
    a = rng.randint(5, 20)
    return rf"What is ${a}^2 - {b} \times ({c} + {d})$?", a * a - b * (c + d)


@recipe("fraction_sum", "Numbers", 1, 3, seconds=(70, 110, 130))
def fraction_sum(rng, step):
    # Bottoms that go into the same small number, so nobody has to work with 154ths
    shared = rng.choice((8, 10, 12, 15, 18, 20, 24, 30))
    bottoms = [n for n in range(2, shared + 1) if shared % n == 0]
    first, second, third = (Fraction(rng.randint(1, bottom - 1), bottom) for bottom in rng.choices(bottoms, k=3))
    if step == 2:
        first, second = proper_fraction(rng, 6), proper_fraction(rng, 6)
    one, two, three = (frac(f.numerator, f.denominator) for f in (first, second, third))
    if step == 0:
        return f"What is ${one} + {two}$?", first + second
    if step == 1:
        return f"What is ${one} + {two} - {three}$?", first + second - third
    return rf"What is ${one} \times {two} + {three}$?", first * second + third


@recipe("triangle_angles", "Geometry", 1, 2, seconds=(55, 90))
def triangle_angles(rng, step):
    if step == 0:
        a = rng.randint(20, 100)
        b = rng.randint(15, 165 - a)
        return (
            rf"Two angles of a triangle are ${a}^\circ$ and ${b}^\circ$. How many degrees is the third angle?",
            180 - a - b,
            draw.triangle(a, b),
        )
    total = rng.choice((9, 10, 12, 15, 18, 20, 30, 36, 45, 60))
    a, b = sorted(rng.sample(range(1, total), 2))
    parts = [a, b - a, total - b]
    return (
        f"The angles of a triangle are in the ratio ${parts[0]} : {parts[1]} : {parts[2]}$. "
        "How many degrees is the largest angle?",
        Fraction(180 * max(parts), total),
    )


@recipe("rectangle", "Geometry", 1, 2, seconds=(110, 130))
def rectangle(rng, step):
    width = rng.randint(3, 25)
    longer = rng.randint(1, 20)
    length = width + longer
    around = 2 * (width + length)
    if step == 0:
        return f"A rectangle is ${length}$ cm long and its perimeter is ${around}$ cm. What is its area in cm²?", width * length, draw.rectangle(length, width, draw.cm(length))
    return (
        f"A rectangle is ${longer}$ cm longer than it is wide, and its perimeter is ${around}$ cm. What is its area in cm²?",
        width * length,
    )


@recipe("common_factor", "Numbers", 1, 3, seconds=(100, 80, 90))
def common_factor(rng, step):
    a, b = coprime_pair(rng, 2, 17 + 4 * step)
    shared = rng.randint(3, 30)
    if step == 0:
        return f"What is the greatest common factor of ${shared * a}$ and ${shared * b}$?", shared
    if step == 1:
        shared = rng.randint(2, 12)
        return f"What is the least common multiple of ${shared * a}$ and ${shared * b}$?", shared * a * b
    c = rng.randint(2, 25)
    numbers = [shared * a, shared * b, shared * c]
    return f"What is the greatest common factor of {listed(numbers)}?", gcd(*numbers)


@recipe("sequence_term", "Algebra", 1, 3, seconds=(80, 90, 110))
def sequence_term(rng, step):
    first, gap, place = rng.randint(1, 30), rng.randint(2, 12), rng.randint(10, 60)
    if step == 1:
        first, gap = rng.randint(50, 200), -gap
    if step < 2:
        shown = ", ".join(str(first + gap * n) for n in range(4))
        return (
            rf"The sequence ${shown}, \dots$ goes on in the same way. What is term number ${place}$?",
            first + gap * (place - 1),
        )
    low, high = sorted(rng.sample(range(2, 15), 2))
    term = lambda n: first + gap * (n - 1)  # noqa: E731
    return (
        f"A sequence goes up by the same amount each time. Term ${low}$ is ${term(low)}$ and term ${high}$ is ${term(high)}$. "
        f"What is term ${place + 5}$?",
        term(place + 5),
    )


# Two speeds, there and back, with a whole number for the average
ROUND_TRIPS = [(a, b) for a in range(10, 121) for b in range(10, 121) if a != b and 2 * a * b % (a + b) == 0]


@recipe("speed", "Numbers", 1, 3, seconds=(75, 80, 170))
def speed(rng, step):
    if step == 0:
        pace, hours, more = rng.randint(8, 95), rng.randint(2, 6), rng.randint(7, 15)
        return (
            f"A car drives ${pace * hours}$ km in ${hours}$ hours at a steady speed. How many km does it drive in ${more}$ hours?",
            pace * more,
        )
    if step == 1:
        while True:
            distance, minutes = rng.randint(2, 90), rng.randint(5, 150)
            if 60 * distance % minutes == 0 and 5 <= 60 * distance // minutes <= 120:
                break
        return (
            f"A cyclist rides ${distance}$ km in ${minutes}$ minutes at a steady speed. What is the speed in km per hour?",
            60 * distance // minutes,
        )
    there, back = rng.choice(ROUND_TRIPS)
    return (
        f"Mia drives to a town at ${there}$ km per hour and comes back the same way at ${back}$ km per hour. "
        "What is her average speed for the whole trip, in km per hour?",
        Fraction(2 * there * back, there + back),
    )


@recipe("ratio_share", "Numbers", 1, 2, seconds=(80, 100))
def ratio_share(rng, step):
    a, b = coprime_pair(rng, 1, 12)
    each = rng.randint(3, 40)
    if step == 0:
        return (
            f"Ana and Ben share ${(a + b) * each}$ stickers in the ratio ${a} : {b}$. How many stickers does Ana get?",
            a * each,
        )
    c = rng.randint(1, 12)
    return (
        f"Ana, Ben and Cem share ${(a + b + c) * each}$ stickers in the ratio ${a} : {b} : {c}$. "
        "How many more does the person with the most get than the person with the fewest?",
        (max(a, b, c) - min(a, b, c)) * each,
    )


@recipe("average", "Numbers", 1, 2, seconds=(70, 80))
def average(rng, step):
    numbers = [rng.randint(3, 60) for _ in range(4)]
    if step == 0:
        return f"What is the average of {listed(numbers)}?", Fraction(sum(numbers), 4)
    fifth = rng.randint(3, 60)
    mean = Fraction(sum(numbers) + fifth, 5)
    while mean.denominator != 1:
        fifth += 1
        mean = Fraction(sum(numbers) + fifth, 5)
    return f"The average of five numbers is ${mean}$. Four of them are {listed(numbers)}. What is the fifth?", fifth


@recipe("percent_change", "Numbers", 2, 4, seconds=(80, 110, 100))
def percent_change(rng, step):
    price, up, down = 20 * rng.randint(2, 45), 5 * rng.randint(1, 16), 5 * rng.randint(1, 12)
    if step == 1:
        price = 100 * rng.randint(1, 20)
    if step == 0:
        return rf"A price of ${price}$ goes up by ${up}\%$. What is the new price?", Fraction(price * (100 + up), 100)
    if step == 1:
        return (
            rf"A price of ${price}$ goes up by ${up}\%$ and then down by ${down}\%$. What is the new price?",
            Fraction(price * (100 + up) * (100 - down), 10000),
        )
    now = Fraction(price * (100 - down), 100)
    while now.denominator != 1:
        price += 20
        now = Fraction(price * (100 - down), 100)
    return rf"After a ${down}\%$ discount, a bike costs ${now}$. What did it cost before the discount?", price


@recipe("equation_pair", "Algebra", 2, 4, seconds=(60, 100, 130))
def equation_pair(rng, step):
    x, y, z = (rng.randint(-6, 14) for _ in range(3))
    if step == 0:
        x, y = rng.randint(8, 80), rng.randint(1, 50)
        return f"$x + y = {x + y}$ and $x - y = {x - y}$. What is $x$?", x
    if step == 1:
        while True:
            a, b, c, d = (rng.randint(2, 9) for _ in range(4))
            if a * d != b * c:
                break
        return f"${a}x + {b}y = {a * x + b * y}$ and ${c}x + {d}y = {c * x + d * y}$. What is $x + y$?", x + y
    return f"$x + y = {x + y}$, $y + z = {y + z}$ and $z + x = {z + x}$. What is $xyz$?", x * y * z


@recipe("similar_shapes", "Geometry", 2, 4, seconds=(80, 95, 140))
def similar_shapes(rng, step):
    a, b = sorted(coprime_pair(rng, 2, 12))
    if step < 2:
        size, height = rng.randint(1, 6), rng.randint(2, 15)
        height = height * a if step == 0 else height
        return (
            f"A pole ${height}$ m tall has a shadow ${a * size}$ m long. At the same moment a tower has a shadow ${b * size * 3}$ m long. "
            "How many metres tall is the tower?",
            Fraction(height * b * 3, a),
            draw_more.shadows(height, a * size, b * size * 3),
        )
    scale, side = rng.randint(1, 5), rng.randint(2, 12)
    return (
        f"Two triangles have the same shape. Their areas are ${a * a * scale}$ and ${b * b * scale}$. "
        f"One side of the smaller triangle is ${side * a}$. How long is the matching side of the larger one?",
        side * b,
        draw_more.same_shape(side * a, side * b),
    )


@recipe("quadratic", "Algebra", 3, 4, seconds=(120, 140))
def quadratic(rng, step):
    if step == 0:
        r, s = rng.sample(range(-12, 17), 2)
        return f"What is the larger solution of ${poly([1, -r - s, r * s])} = 0$?", max(r, s)
    while True:
        a, top, s = rng.randint(2, 7), rng.randint(-15, 20), rng.randint(-10, 12)
        if gcd(a, top) == 1 and top != a * s:
            break
    return f"What is the larger solution of ${poly([a, -top - a * s, top * s])} = 0$?", max(Fraction(top, a), Fraction(s))


@recipe("work_together", "Numbers", 3, 5, seconds=(120, 150, 240))
def work_together(rng, step):
    while True:
        a, b, c = rng.sample(range(2, 61), 3)
        time = {
            0: Fraction(a * b, a + b),
            1: Fraction(a * b, abs(a - b)),
            2: Fraction(a * b * c, max(b * c + a * c - a * b, 1)),
        }[step]
        # Nobody waits 300 hours for a pool, and nobody says 96/7 hours
        if time <= 72 and time.denominator in (1, 2, 4, 5) and (step < 2 or b * c + a * c > a * b):
            break
    if step == 0:
        return (
            f"One tap fills a pool in ${a}$ hours and another fills it in ${b}$ hours. "
            "How many hours do they take with both open?",
            time,
        )
    if step == 1:
        both, alone = sorted((a, b))
        return (
            f"Two taps together fill a pool in ${both}$ hours. The first tap alone takes ${alone}$ hours. "
            "How many hours does the second tap take alone?",
            time,
        )
    return (
        f"One tap fills a pool in ${a}$ hours and another in ${b}$ hours, while a drain empties a full pool in ${c}$ hours. "
        "All three are open and the pool starts empty. How many hours until it is full?",
        time,
    )


NEAT_TRIANGLES = [sides for sides in RIGHT_TRIANGLES if sides[2] <= 125]


@recipe("right_triangle", "Geometry", 3, 4, seconds=(150, 200))
def right_triangle(rng, step):
    short, tall, longest = rng.choice(NEAT_TRIANGLES)
    if rng.random() < 0.5:
        short, tall = tall, short
    if step == 0:
        if rng.random() < 0.5:
            return f"The two shorter sides of a right triangle are ${short}$ and ${tall}$. How long is the longest side?", longest, draw_more.right_triangle((short, tall, longest), 2)
        return f"A right triangle has longest side ${longest}$ and another side ${short}$. How long is the third side?", tall, draw_more.right_triangle((short, tall, longest), 1)
    return (
        f"A triangle has two sides of length ${longest}$ and a third side of length ${2 * short}$. What is its area?",
        short * tall,
        draw_more.two_equal_sides(2 * short, longest, tall, unit=False),
    )


def in_base(number: int, base: int) -> str:
    digits = ""
    while number:
        digits = str(number % base) + digits
        number //= base
    return digits or "0"


@recipe("number_bases", "Numbers", 3, 5, seconds=(120, 130, 120))
def number_bases(rng, step):
    base = rng.randint(3, 9)
    if step == 0:
        number = rng.randint(base * base, base**4 - 1)
        return f"The number ${in_base(number, base)}_{{{base}}}$ is written in base ${base}$. What is it in ordinary base ten?", number
    if step == 1:
        number = rng.randint(30, 900)
        return f"How do you write the ordinary number ${number}$ in base ${base}$?", int(in_base(number, base))
    a, b = rng.randint(base, base**3), rng.randint(base, base**3)
    return (
        f"The numbers ${in_base(a, base)}_{{{base}}}$ and ${in_base(b, base)}_{{{base}}}$ are written in base ${base}$. "
        f"What is their sum, also written in base ${base}$?",
        int(in_base(a + b, base)),
    )


@recipe("last_digit", "Numbers", 3, 5, seconds=(80, 110, 130))
def last_digit(rng, step):
    bases = [rng.choice([n for n in range(2, 100) if n % 10 not in (0, 1, 5)]) for _ in range(step + 1)]
    powers = [rng.randint(11, 400) for _ in bases]
    shown = " + ".join(f"{base}^{{{power}}}" for base, power in zip(bases, powers))
    return f"What is the last digit of ${shown}$?", sum(pow(base, power, 10) for base, power in zip(bases, powers)) % 10


@recipe("functions", "Algebra", 3, 4, seconds=(80, 110))
def functions(rng, step):
    a, b, c = rng.randint(2, 9), rng.randint(-12, 12), rng.randint(-12, 12)
    if step == 0:
        x = rng.randint(-6, 9)
        return f"$f(x) = {poly([a, b])}$ and $g(x) = {poly([1, 0, c])}$. What is $f(g({x}))$?", a * (x * x + c) + b
    x = rng.randint(-9, 12)
    return f"$f(x) = {poly([a, b])}$. For which $x$ is $f(f(x)) = {a * (a * x + b) + b}$?", x


@recipe("long_sum", "Algebra", 3, 5, seconds=(130, 120, 130))
def long_sum(rng, step):
    k = rng.randint(2, 15)
    if step == 0:
        k, n = rng.randint(2, 15), rng.randint(10, 50)
        return rf"What is ${k} + {2 * k} + {3 * k} + \dots + {n * k}$?", k * n * (n + 1) // 2
    if step == 1:
        start = rng.randint(5, 80)
        end = start + rng.randint(15, 50)
        return f"What is the sum of all whole numbers from ${start}$ to ${end}$?", (start + end) * (end - start + 1) // 2
    n = rng.randint(30, 90)
    many = n // k
    return (
        f"What is the sum of all whole numbers from $1$ to ${n}$ that are not multiples of ${k}$?",
        n * (n + 1) // 2 - k * many * (many + 1) // 2,
    )


@recipe("two_dice", "Chance", 3, 5, seconds=(120, 140, 180))
def two_dice(rng, step):
    a, b = rng.randint(4, 20), rng.randint(4, 20)
    start = f"Two fair dice have ${a}$ and ${b}$ sides, each numbered from $1$ up. What is the chance that "
    rolls = [(i, j) for i in range(1, a + 1) for j in range(1, b + 1)]
    if step == 0:
        goal = rng.randint(3, a + b - 1)
        return f"{start}they add up to ${goal}$?", Fraction(sum(i + j == goal for i, j in rolls), a * b)
    if step == 1:
        goal = rng.randint(5, a + b - 2)
        return f"{start}they add up to ${goal}$ or more?", Fraction(sum(i + j >= goal for i, j in rolls), a * b)
    goal = rng.randint(6, a * b // 2)
    return f"{start}multiplying them gives ${goal}$ or less?", Fraction(sum(i * j <= goal for i, j in rolls), a * b)


