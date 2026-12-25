# api/app/recipes/middle.py
"""Recipes that start at levels 4 to 6: strong high-school maths and early competition problems."""

from collections import Counter
from fractions import Fraction
from math import comb, factorial, gcd

from app.recipes.base import (
    RIGHT_TRIANGLES,
    coprime_pair,
    count_divisors,
    frac,
    listed,
    poly,
    recipe,
    rich_number,
    totient,
)


@recipe("count_divisors", "Numbers", 4, 6, seconds=(100, 110, 140))
def divisors(rng, step):
    if step < 2:
        number = rich_number(rng, 40, 900, 6) if step == 0 else rich_number(rng, 900, 9000, 10)
        return f"How many positive divisors does ${number}$ have?", count_divisors(number)
    number, part = rich_number(rng, 100, 2000, 6), rng.randint(2, 12)
    return (
        f"How many of the positive divisors of ${number * part}$ are multiples of ${part}$?",
        count_divisors(number),
    )


@recipe("count_multiples", "Counting", 4, 7, seconds=(120, 130, 180, 210))
def multiples(rng, step):
    a, b, c = sorted(rng.sample(range(2, 16), 3))
    top = rng.randint(100, 900)
    start = f"How many whole numbers from $1$ to ${top}$ are "
    numbers = range(1, top + 1)
    if step == 0:
        return f"{start}divisible by ${a}$ or by ${b}$ (or by both)?", sum(n % a == 0 or n % b == 0 for n in numbers)
    if step == 1:
        return f"{start}divisible by ${a}$ but not by ${b}$?", sum(n % a == 0 and n % b != 0 for n in numbers)
    if step == 2:
        return (
            f"{start}not divisible by any of {listed([a, b, c])}?",
            sum(n % a != 0 and n % b != 0 and n % c != 0 for n in numbers),
        )
    return (
        f"{start}divisible by exactly one of {listed([a, b, c])}?",
        sum((n % a == 0) + (n % b == 0) + (n % c == 0) == 1 for n in numbers),
    )


@recipe("remainder_of_a_polynomial", "Algebra", 4, 6, seconds=(90, 140, 170))
def polynomial_remainder(rng, step):
    a, b, c = (rng.randint(-9, 9) for _ in range(3))
    p, q = rng.sample([n for n in range(-6, 9) if n != 0], 2)
    away = lambda n: poly([1, -n])  # noqa: E731
    if step == 0:
        return (
            f"What is the remainder when ${poly([1, a, b, c])}$ is divided by ${away(p)}$?",
            p**3 + a * p * p + b * p + c,
        )
    if step == 1:
        return (
            f"When $x^2 + ax + b$ is divided by ${away(p)}$ the remainder is ${p * p + a * p + b}$, "
            f"and when it is divided by ${away(q)}$ the remainder is ${q * q + a * q + b}$. What is $a + b$?",
            a + b,
        )
    n = rng.randint(20, 90)
    return (
        f"A polynomial leaves remainder ${a * p + b}$ when divided by ${away(p)}$ and remainder ${a * q + b}$ when divided by ${away(q)}$. "
        f"Its remainder when divided by $({away(p)})({away(q)})$ is $R(x)$. What is $R({n})$?",
        a * n + b,
    )


@recipe("follow_the_rule", "Algebra", 4, 6, seconds=(110, 140, 190))
def recurrence(rng, step):
    first, second = rng.randint(1, 9), rng.randint(1, 9)
    if step == 0:
        k, add, place = rng.randint(2, 4), rng.randint(-5, 9), rng.randint(4, 6)
        value = first
        for _ in range(place - 1):
            value = k * value + add
        rule = poly([k, add], "a_n")
        return f"A sequence starts with $a_1 = {first}$, and $a_{{n+1}} = {rule}$. What is $a_{{{place}}}$?", value
    if step == 1:
        p, q, place = rng.randint(1, 3), rng.randint(1, 3), rng.randint(6, 8)
        terms = [first, second]
        while len(terms) < place:
            terms.append(p * terms[-1] + q * terms[-2])
        left = "" if p == 1 else p
        right = "" if q == 1 else q
        return (
            f"A sequence starts with $a_1 = {first}$ and $a_2 = {second}$, and $a_{{n+2}} = {left}a_{{n+1}} + {right}a_n$. "
            f"What is $a_{{{place}}}$?",
            terms[-1],
        )
    c, d, place = rng.randint(1, 9), rng.randint(1, 20), rng.randint(20, 80)
    return (
        f"A sequence starts with $a_1 = {first}$, and $a_{{n+1}} = a_n + {poly([c, d], 'n')}$. What is $a_{{{place}}}$?",
        first + c * place * (place - 1) // 2 + d * (place - 1),
    )


@recipe("geometric_sum", "Algebra", 4, 5, seconds=(100, 100))
def geometric_sum(rng, step):
    first = rng.randint(1, 30)
    if step == 0:
        ratio, terms = rng.randint(2, 5), rng.randint(5, 9)
        shown = " + ".join(str(first * ratio**n) for n in range(3))
        return (
            rf"Each number is ${ratio}$ times the one before: ${shown} + \dots + {first * ratio ** (terms - 1)}$. What is the sum?",
            first * (ratio**terms - 1) // (ratio - 1),
        )
    top, bottom = sorted(coprime_pair(rng, 1, 12))
    ratio = Fraction(top, bottom)
    return (
        f"The first number is ${first}$, and each number after it is ${frac(top, bottom)}$ of the one before. "
        "The list never ends. What do all the numbers add up to?",
        first / (1 - ratio),
    )


@recipe("balls_from_a_bag", "Chance", 4, 7, seconds=(100, 110, 150, 210))
def balls(rng, step):
    r, b, g = rng.randint(3, 14), rng.randint(3, 14), rng.randint(3, 14)
    if step < 2:
        start = f"A bag holds ${r}$ red and ${b}$ blue balls. You take out two without looking. What is the chance that "
        if step == 0:
            return f"{start}both are red?", Fraction(comb(r, 2), comb(r + b, 2))
        return f"{start}they have different colours?", Fraction(r * b, comb(r + b, 2))
    start = f"A bag holds ${r}$ red, ${b}$ blue and ${g}$ green balls. You take out three without looking. What is the chance that "
    ways = comb(r + b + g, 3)
    if step == 2:
        return f"{start}they all have different colours?", Fraction(r * b * g, ways)
    return f"{start}exactly two of them have the same colour?", 1 - Fraction(r * b * g + comb(r, 3) + comb(b, 3) + comb(g, 3), ways)


def arrangements_of(digits: list[int]) -> int:
    ways = factorial(len(digits))
    for repeats in Counter(digits).values():
        ways //= factorial(repeats)
    return ways


@recipe("arrange_digits", "Counting", 4, 6, seconds=(110, 130, 160))
def arrange_digits(rng, step):
    size = rng.randint(5, 7)
    kinds = rng.sample(range(1, 10), rng.randint(3, size - 1))
    digits = kinds + [rng.choice(kinds) for _ in range(size - len(kinds))]
    if step == 1:
        digits[0] = 0
    if step == 2:
        while not (any(d % 2 for d in digits) and any(d % 2 == 0 for d in digits)):
            digits[rng.randrange(size)] = rng.randint(1, 9)
    digits.sort()
    start = f"Using each of the digits {listed(digits)} exactly once, how many different "
    if step == 0:
        return f"{start}${size}$-digit numbers can you make?", arrangements_of(digits)
    if step == 1:
        zeros = digits.count(0)
        return (
            f"{start}${size}$-digit numbers can you make? A number can't start with $0$.",
            arrangements_of(digits) * (size - zeros) // size,
        )
    evens = sum(d % 2 == 0 for d in digits)
    return f"{start}even ${size}$-digit numbers can you make?", arrangements_of(digits) * evens // size


@recipe("pick_a_team", "Counting", 4, 6, seconds=(110, 150, 160))
def pick_a_team(rng, step):
    girls, boys, team = rng.randint(4, 14), rng.randint(4, 14), rng.randint(3, 5)
    if step == 0:
        a = rng.randint(1, team - 1)
        return (
            f"A club has ${girls}$ girls and ${boys}$ boys. In how many ways can you choose a team of "
            f"${a}$ {'girl' if a == 1 else 'girls'} and ${team - a}$ {'boy' if team - a == 1 else 'boys'}?",
            comb(girls, a) * comb(boys, team - a),
        )
    least = step
    ways = sum(comb(girls, a) * comb(boys, team - a) for a in range(least, team + 1))
    return (
        f"A club has ${girls}$ girls and ${boys}$ boys. In how many ways can you choose a team of ${team}$ people "
        f"with at least ${least}$ {'girl' if least == 1 else 'girls'}?",
        ways,
    )


@recipe("triangle_from_corners", "Geometry", 4, 5, seconds=(120, 160))
def triangle_from_corners(rng, step):
    reach = 9 + 6 * step
    while True:
        corners = [(rng.randint(-reach, reach), rng.randint(-reach, reach)) for _ in range(3)]
        if step == 0:
            corners[0] = (0, 0)
        (x1, y1), (x2, y2), (x3, y3) = corners
        doubled = abs((x2 - x1) * (y3 - y1) - (x3 - x1) * (y2 - y1))
        if doubled > 4:
            break
    shown = listed([f"({x}, {y})" for x, y in corners])
    return f"What is the area of the triangle with corners {shown}?", Fraction(doubled, 2)


@recipe("box", "Geometry", 4, 5, seconds=(130, 150))
def box(rng, step):
    a, b, c = sorted(rng.choices(range(2, 25), k=3))
    if step == 0:
        return f"Three faces of a box that meet at one corner have areas {listed([a * b, a * c, b * c])}. What is its volume?", a * b * c
    return (
        f"The $12$ edges of a box add up to ${4 * (a + b + c)}$, and its $6$ faces have a total area of ${2 * (a * b + b * c + c * a)}$. "
        "Its longest diagonal has length $d$. What is $d^2$?",
        a * a + b * b + c * c,
    )


@recipe("mixture", "Numbers", 4, 5, seconds=(120, 140))
def mixture(rng, step):
    x, y = rng.randint(2, 40), rng.randint(2, 40)
    p, q = rng.sample(range(5, 90, 5), 2)
    if step == 0:
        # A percentage with a third in it looks strange
        while Fraction(x * p + y * q, x + y).denominator not in (1, 2):
            x, y = rng.randint(2, 40), rng.randint(2, 40)
        return (
            rf"You mix ${x}$ litres of a drink that is ${p}\%$ juice with ${y}$ litres of one that is ${q}\%$ juice. "
            "What percent of the mix is juice?",
            Fraction(x * p + y * q, x + y),
        )
    p, q = max(p, q), min(p, q)
    return (
        rf"How many litres of pure water do you add to ${x}$ litres of ${p}\%$ salt water to make it ${q}\%$ salt water?",
        Fraction(x * (p - q), q),
    )


@recipe("sums_of_solutions", "Algebra", 5, 7, seconds=(100, 130, 130))
def sums_of_solutions(rng, step):
    while True:
        p, q = rng.randint(3, 20), rng.randint(1, 40)
        if p * p > 4 * q:
            break
    start = f"$r$ and $s$ are the two solutions of ${poly([1, -p, q])} = 0$. What is "
    squares = p * p - 2 * q
    if step == 0:
        return f"{start}$r^2 + s^2$?", squares
    if step == 1:
        return f"{start}$r^3 + s^3$?", p**3 - 3 * p * q
    if rng.random() < 0.5:
        return f"{start}$r^4 + s^4$?", squares * squares - 2 * q * q
    return rf"{start}$\frac{{r}}{{s}} + \frac{{s}}{{r}}$?", Fraction(squares, q)


@recipe("remainder_of_a_power", "Numbers", 5, 8, seconds=(130, 140, 170, 200))
def remainder_of_a_power(rng, step):
    m = rng.randint(6, 13) if step == 0 else rng.randint(13, 60) if step < 3 else rng.randint(60, 200)
    a, b = rng.randint(2, 40), rng.randint(2, 40)
    n, k = rng.randint(20, 100 * (step + 1)), rng.randint(20, 400)
    if step in (0, 1, 3):
        return f"What is the remainder when ${a}^{{{n}}}$ is divided by ${m}$?", pow(a, n, m)
    return f"What is the remainder when ${a}^{{{n}}} + {b}^{{{k}}}$ is divided by ${m}$?", (pow(a, n, m) + pow(b, k, m)) % m


@recipe("numbers_with_a_digit", "Counting", 5, 7, seconds=(140, 180, 200))
def numbers_with_a_digit(rng, step):
    digit = str(rng.randint(1, 9))
    if step < 2:
        top = rng.randint(100, 999) if step == 0 else rng.randint(1000, 5000)
        return (
            f"How many whole numbers from $1$ to ${top}$ contain the digit ${digit}$ at least once?",
            sum(digit in str(n) for n in range(1, top + 1)),
        )
    low, high = rng.randint(10, 600), rng.randint(700, 3000)
    return (
        f"You write down every whole number from ${low}$ to ${high}$. How many times do you write the digit ${digit}$?",
        sum(str(n).count(digit) for n in range(low, high + 1)),
    )


@recipe("sum_that_collapses", "Algebra", 6, 7, seconds=(130, 170))
def sum_that_collapses(rng, step):
    # Starting at a small number keeps the answer short
    start, gap, terms = rng.choice((1, 1, 1, 2, 2, 3, 4, 5, 6)), 1 if step == 0 else rng.randint(2, 7), rng.randint(5, 98)
    points = [start + gap * n for n in range(terms + 1)]
    piece = lambda n: rf"\frac{{1}}{{{points[n]} \cdot {points[n + 1]}}}"  # noqa: E731
    return (
        rf"What is ${piece(0)} + {piece(1)} + \dots + {piece(terms - 1)}$?",
        Fraction(terms, points[0] * points[-1]),
    )


def power_in_factorial(number: int, prime: int) -> int:
    total = 0
    while number:
        number //= prime
        total += number
    return total


@recipe("inside_a_factorial", "Numbers", 6, 7, seconds=(120, 150))
def inside_a_factorial(rng, step):
    if step == 0:
        number = rng.randint(30, 3000)
        return f"How many zeros are at the end of ${number}!$?", power_in_factorial(number, 5)
    number, prime = rng.randint(50, 1500), rng.choice((2, 3, 7, 11, 13))
    return (
        f"What is the largest whole number $k$ for which ${prime}^k$ divides ${number}!$?",
        power_in_factorial(number, prime),
    )


@recipe("no_shared_factor", "Numbers", 6, 8, seconds=(140, 170, 190))
def no_shared_factor(rng, step):
    number = rich_number(rng, 40, 800, 6) if step < 2 else rich_number(rng, 20, 300, 4)
    if step == 0:
        return f"How many whole numbers from $1$ to ${number}$ have no common factor with ${number}$ except $1$?", totient(number)
    if step == 1:
        top = rng.randint(200, 1500)
        number = rich_number(rng, 12, 200, 6)
        return (
            f"How many whole numbers from $1$ to ${top}$ have no common factor with ${number}$ except $1$?",
            sum(gcd(n, number) == 1 for n in range(1, top + 1)),
        )
    return (
        f"What is the sum of all whole numbers from $1$ to ${number}$ that have no common factor with ${number}$ except $1$?",
        number * totient(number) // 2,
    )


@recipe("matching_remainders", "Numbers", 6, 8, seconds=(150, 200, 240))
def matching_remainders(rng, step):
    while True:
        mods = [rng.randint(4, 16) for _ in range(2 if step == 0 else 3)]
        if all(gcd(a, b) == 1 for i, a in enumerate(mods) for b in mods[:i]):
            break
    mods.sort()
    left = [rng.randint(1, m - 1) for m in mods]
    everything = 1
    for m in mods:
        everything *= m
    smallest = next(n for n in range(1, everything + 1) if all(n % m == r for m, r in zip(mods, left)))
    rules = [f"remainder ${r}$ when divided by ${m}$" for m, r in zip(mods, left)]
    told = f"{', '.join(rules[:-1])} and {rules[-1]}"
    if step < 2:
        return f"What is the smallest positive whole number that leaves {told}?", smallest
    top = rng.randint(2, 6) * everything + rng.randint(1, everything)
    return (
        f"What is the largest whole number below ${top}$ that leaves {told}?",
        smallest + (top - 1 - smallest) // everything * everything,
    )


@recipe("unfair_coin", "Chance", 6, 8, seconds=(120, 170, 190))
def unfair_coin(rng, step):
    bottom = rng.randint(3, 10)
    top = rng.randint(1, bottom - 1)
    p = Fraction(top, bottom)
    shown = frac(p.numerator, p.denominator)
    if step == 2:
        second = Fraction(rng.randint(1, 8), 9)
        return (
            f"Ana's coin lands heads with chance ${shown}$ and Ben's with chance ${frac(second.numerator, second.denominator)}$. "
            "They take turns flipping, each their own coin, and Ana goes first. The first to get heads wins. What is the chance that Ana wins?",
            p / (1 - (1 - p) * (1 - second)),
        )
    flips = rng.randint(3, 7)
    heads = rng.randint(1, flips - 1)
    word = rng.choice(("head", "tail"))
    if word == "tail":
        p = 1 - p
    chance = lambda k: comb(flips, k) * p**k * (1 - p) ** (flips - k)  # noqa: E731
    start = f"A coin lands heads with chance ${shown}$. You flip it ${flips}$ times. What is the chance of getting "
    word += "" if heads == 1 else "s"
    if step == 0:
        return f"{start}exactly ${heads}$ {word}?", chance(heads)
    return f"{start}at least ${heads}$ {word}?", sum(chance(k) for k in range(heads, flips + 1))


@recipe("count_solutions", "Counting", 6, 8, seconds=(170, 170, 240))
def count_solutions(rng, step):
    total = rng.randint(12, 45)
    if step == 0:
        letters = rng.choice(("x + y + z", "w + x + y + z", "v + w + x + y + z"))
        more, least = letters.count("+"), rng.randint(0, 4)
        total += 4 * more
        return (
            f"How many solutions does ${letters} = {total}$ have in whole numbers that are ${least}$ or more?",
            comb(total - least * (more + 1) + more, more),
        )
    if step == 1:
        a, b, c = (rng.randint(1, 7) for _ in range(3))
        total += 12
        rest = total - a - b - c
        return (
            f"How many solutions in whole numbers does $x + y + z = {total}$ have, "
            rf"if $x \ge {a}$, $y \ge {b}$ and $z \ge {c}$?",
            comb(rest + 2, 2) if rest >= 0 else 0,
        )
    a, b, c = (rng.randint(6, 30) for _ in range(3))
    total = rng.randint(max(a, b, c), a + b + c - 3)
    return (
        f"How many solutions in whole numbers does $x + y + z = {total}$ have, "
        rf"if $0 \le x \le {a}$, $0 \le y \le {b}$ and $0 \le z \le {c}$?",
        sum(0 <= total - x - y <= c for x in range(a + 1) for y in range(b + 1)),
    )


def _whole_triangles() -> list[tuple[int, int, int, int]]:
    """Triangles whose sides, and height onto the last side, are whole numbers: two right triangles joined at that height."""
    by_height: dict[int, list[tuple[int, int]]] = {}
    for short, tall, longest in RIGHT_TRIANGLES:
        if longest <= 120:
            by_height.setdefault(short, []).append((tall, longest))
            by_height.setdefault(tall, []).append((short, longest))
    found = []
    for height, pairs in by_height.items():
        for i, (foot1, side1) in enumerate(pairs):
            for foot2, side2 in pairs[: i + 1]:
                found.append((side1, side2, foot1 + foot2, height))
                if foot1 != foot2:
                    found.append((side1, side2, abs(foot1 - foot2), height))
    return sorted(set(found))


WHOLE_TRIANGLES = _whole_triangles()


@recipe("triangle_from_sides", "Geometry", 6, 7, seconds=(190, 220))
def triangle_from_sides(rng, step):
    a, b, c, height = rng.choice(WHOLE_TRIANGLES)
    area = Fraction(c * height, 2)
    sides = [a, b, c]
    rng.shuffle(sides)
    if step == 0:
        return f"A triangle has sides {listed(sides)}. What is its area?", area
    if rng.random() < 0.5:
        return f"A triangle has sides {listed(sides)}. What is the radius of the circle that touches all three sides from inside?", 2 * area / sum(sides)
    return f"A triangle has sides {listed(sides)}. How long is the height onto the side of length ${sides[0]}$?", 2 * area / sides[0]


@recipe("points_on_a_line", "Geometry", 6, 7, seconds=(130, 160))
def points_on_a_line(rng, step):
    dx, dy = coprime_pair(rng, 1, 9)
    pieces = rng.randint(4, 40)
    x, y = rng.randint(-20, 20), rng.randint(-20, 20)
    end = (x + dx * pieces, y - dy * pieces if rng.random() < 0.5 else y + dy * pieces)
    if step == 0:
        return (
            f"How many points with whole-number coordinates lie on the line segment from $({x}, {y})$ to $({end[0]}, {end[1]})$? Count both ends.",
            pieces + 1,
        )
    a, b = coprime_pair(rng, 2, 14)
    size, more = rng.randint(2, 12), rng.randint(0, 3)
    top = a * b * size + a * more
    return (
        f"The line ${a}x + {b}y = {top}$ passes through how many points where $x$ and $y$ are both whole numbers that are $0$ or more?",
        sum((top - a * x) % b == 0 for x in range(top // a + 1)),
    )


@recipe("sum_of_divisors", "Numbers", 6, 7, seconds=(130, 170))
def sum_of_divisors(rng, step):
    number = rich_number(rng, 60, 3000, 8)
    parts = [d for d in range(1, number + 1) if number % d == 0]
    if step == 0:
        return f"What is the sum of all positive divisors of ${number}$?", sum(parts)
    if rng.random() < 0.5 and number % 2 == 0:
        return f"What is the sum of all even positive divisors of ${number}$?", sum(d for d in parts if d % 2 == 0)
    return (
        rf"The positive divisors of ${number}$ are $d_1, d_2, \dots, d_k$. What is "
        rf"$\frac{{1}}{{d_1}} + \frac{{1}}{{d_2}} + \dots + \frac{{1}}{{d_k}}$?",
        Fraction(sum(parts), number),
    )


