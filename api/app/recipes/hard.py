# api/app/recipes/hard.py
"""Recipes that start at levels 7 to 10: competition maths. Each one hides an idea that makes it short."""

from fractions import Fraction
from math import comb, gcd, isqrt

from app.recipes.base import count_divisors, coprime_pair, factors, listed, poly, recipe, rich_number, totient


@recipe("pairs_on_a_line", "Numbers", 7, 9, seconds=(180, 210, 240))
def pairs_on_a_line(rng, step):
    a, b = coprime_pair(rng, 2, 15)
    if step < 2:
        top = rng.randint(100, 500) if step == 0 else rng.randint(500, 3000)
        return (
            f"How many pairs $(x, y)$ of positive whole numbers satisfy ${a}x + {b}y = {top}$?",
            sum(top - a * x > 0 and (top - a * x) % b == 0 for x in range(1, top // a + 1)),
        )
    # Few enough cases to try them one by one
    c = rng.randint(2, 15)
    top = rng.randint(4, 12) * max(a, b, c) + rng.randint(0, 9)
    return (
        f"How many triples $(x, y, z)$ of positive whole numbers satisfy ${a}x + {b}y + {c}z = {top}$?",
        sum(
            top - a * x - c * z > 0 and (top - a * x - c * z) % b == 0
            for x in range(1, top // a + 1)
            for z in range(1, top // c + 1)
        ),
    )


@recipe("walk_on_a_grid", "Counting", 7, 8, seconds=(200, 240))
def walk_on_a_grid(rng, step):
    w, h = rng.randint(4, 9), rng.randint(4, 9)
    a, b = rng.randint(1, w - 1), rng.randint(1, h - 1)
    through = lambda x, y: comb(x + y, x)  # noqa: E731
    start = f"You walk from $(0, 0)$ to $({w}, {h})$. Every step goes $1$ right or $1$ up. How many different walks "
    everything = through(w, h)
    first = through(a, b) * through(w - a, h - b)
    if step == 0:
        return f"{start}avoid the point $({a}, {b})$?", everything - first
    while True:
        c, d = rng.randint(1, w - 1), rng.randint(1, h - 1)
        if (c, d) != (a, b):
            break
    second = through(c, d) * through(w - c, h - d)
    both = 0
    if c >= a and d >= b:
        both = through(a, b) * through(c - a, d - b) * through(w - c, h - d)
    elif c <= a and d <= b:
        both = through(c, d) * through(a - c, b - d) * through(w - a, h - b)
    return f"{start}avoid both $({a}, {b})$ and $({c}, {d})$?", everything - first - second + both


def square_differences(number: int) -> list[int]:
    """Every a with a² - b² = number for some b > 0, biggest first. Each comes from splitting the number
    into two factors that are both even or both odd: a is their middle."""
    return [
        (d + number // d) // 2
        for d in range(1, isqrt(number) + 1)
        if d * d < number and number % d == 0 and (number // d - d) % 2 == 0
    ]


@recipe("difference_of_squares", "Numbers", 7, 8, seconds=(200, 230))
def difference_of_squares(rng, step):
    while True:
        number = rng.randint(40, 1000) if step == 0 else rng.randint(1000, 12000)
        ways = square_differences(number)
        if len(ways) >= 2 + step:
            return (
                f"Positive whole numbers $a$ and $b$ satisfy $a^2 - b^2 = {number}$. What do all the possible values of $a$ add up to?",
                sum(ways),
            )


@recipe("ways_to_pay", "Counting", 7, 9, seconds=(200, 270, 270))
def ways_to_pay(rng, step):
    while True:
        coins = sorted(rng.sample(range(2, 16), 3 if step == 0 else 4))
        top = rng.randint(30, 90)
        left = max(top - sum(coins), 0) if step == 2 else top
        ways = [1] + [0] * left
        for coin in coins:
            for amount in range(coin, left + 1):
                ways[amount] += ways[amount - coin]
        if 2 <= ways[left] <= 40:
            break
    extra = ", using each kind at least once" if step == 2 else ""
    return (
        f"A country has coins worth {listed(coins)}. In how many ways can you pay exactly ${top}${extra}? The order of the coins doesn't matter.",
        ways[left],
    )


@recipe("two_unit_fractions", "Numbers", 8, 9, seconds=(180, 210))
def two_unit_fractions(rng, step):
    number = rich_number(rng, 6, 500 + 499 * step, 4)
    everything = count_divisors(number * number)
    equation = rf"\frac{{1}}{{x}} + \frac{{1}}{{y}} = \frac{{1}}{{{number}}}"
    if step == 0:
        return f"How many ordered pairs $(x, y)$ of positive whole numbers satisfy ${equation}$?", everything
    return f"How many pairs of positive whole numbers with $x < y$ satisfy ${equation}$?", (everything - 1) // 2


@recipe("pairs_with_a_multiple", "Numbers", 8, 9, seconds=(170, 200))
def pairs_with_a_multiple(rng, step):
    if step == 0:
        number = rich_number(rng, 30, 5000, 6)
        ways = 1
        for power in factors(number).values():
            ways *= 2 * power + 1
        return f"How many ordered pairs $(a, b)$ of positive whole numbers have least common multiple ${number}$?", ways
    shared, rest = rng.randint(2, 30), rich_number(rng, 6, 900, 4)
    splits = [d + rest // d for d in range(1, rest + 1) if rest % d == 0 and gcd(d, rest // d) == 1]
    return (
        f"Two positive whole numbers have greatest common factor ${shared}$ and least common multiple ${shared * rest}$. "
        "What is the smallest their sum can be?",
        shared * min(splits),
    )


@recipe("numbers_in_a_row", "Numbers", 8, 9, seconds=(220, 240))
def numbers_in_a_row(rng, step):
    while True:
        number = rng.randint(30, 1500) if step == 0 else rng.randint(1500, 20000)
        # A row of k numbers starting at s adds up to k * s + k(k - 1) / 2
        starts = [
            (number - k * (k - 1) // 2) // k
            for k in range(2, isqrt(2 * number) + 1)
            if (number - k * (k - 1) // 2) % k == 0 and number > k * (k - 1) // 2
        ]
        if len(starts) >= 2:
            return (
                f"${number}$ is written as a sum of positive whole numbers in a row, like $4 + 5 + 6 = 15$, using as many numbers as possible. "
                "What is the smallest number in that sum?",
                starts[-1],
            )


@recipe("three_factors", "Counting", 8, 9, seconds=(200, 220))
def three_factors(rng, step):
    number = rich_number(rng, 12, 3000, 6)
    ordered = 1
    for power in factors(number).values():
        ordered *= comb(power + 2, 2)
    if step == 0:
        return f"How many ordered triples $(a, b, c)$ of positive whole numbers satisfy $abc = {number}$?", ordered
    parts = [d for d in range(1, number + 1) if number % d == 0]
    ways = sum(number % (a * b) == 0 and number // (a * b) >= b for a in parts for b in parts if a <= b)
    return (
        rf"How many triples of positive whole numbers with $a \le b \le c$ satisfy $abc = {number}$?",
        ways,
    )


@recipe("line_inside_a_triangle", "Geometry", 8, 9, seconds=(190, 250))
def line_inside_a_triangle(rng, step):
    while True:
        a, b, c = (rng.randint(4, 40) for _ in range(3))
        if a < b + c and b < a + c and c < a + b and b != c:
            break
    start = f"In triangle $ABC$, $BC = {a}$, $CA = {b}$ and $AB = {c}$. "
    if step == 0:
        return f"{start}$M$ is the middle of $BC$. What is $AM^2$?", Fraction(2 * b * b + 2 * c * c - a * a, 4)
    return (
        f"{start}The line that cuts the angle at $A$ in half meets $BC$ at $D$. What is $AD^2$?",
        b * c * (1 - Fraction(a * a, (b + c) ** 2)),
    )


@recipe("points_inside_a_triangle", "Geometry", 8, 9, seconds=(240, 240))
def points_inside_a_triangle(rng, step):
    reach = 12 + 18 * step
    while True:
        x1, y1, x2, y2 = (rng.randint(0, reach) for _ in range(4))
        doubled = abs(x1 * y2 - x2 * y1)
        if doubled >= 20:
            break
    edge = gcd(x1, y1) + gcd(x2, y2) + gcd(abs(x2 - x1), abs(y2 - y1))
    return (
        f"How many points with whole-number coordinates lie strictly inside the triangle with corners {listed(['(0, 0)', f'({x1}, {y1})', f'({x2}, {y2})'])}?",
        (doubled - edge + 2) // 2,
    )


@recipe("remainder_far_along", "Numbers", 8, 10, seconds=(220, 240, 240))
def remainder_far_along(rng, step):
    a, b = rng.randint(1, 9), rng.randint(1, 9)
    p, q = (1, 1) if step == 0 else (rng.randint(1, 5), rng.randint(1, 5))
    m, place = rng.randint(5, 9 + 6 * step), rng.randint(50, 100 * (step + 1) ** 2)
    terms = [a, b]
    while len(terms) < place:
        terms.append((p * terms[-1] + q * terms[-2]) % m)
    left, right = ("" if n == 1 else n for n in (p, q))
    return (
        f"A sequence starts with $a_1 = {a}$ and $a_2 = {b}$, and $a_{{n+2}} = {left}a_{{n+1}} + {right}a_n$. "
        f"What is the remainder when $a_{{{place}}}$ is divided by ${m}$?",
        terms[place - 1] % m,
    )


@recipe("when_does_it_divide", "Numbers", 8, 10, seconds=(220, 260, 300))
def when_does_it_divide(rng, step):
    primes = (5, 7, 11, 13, 17, 19, 23)
    while True:
        m = 1
        for prime in rng.sample(primes[: 7 - 2 * (step == 2)], step + 1):
            m *= prime
        middle, last = rng.randint(-9, 9), rng.randint(-12, 12)
        shape = [1, middle, last] if step < 2 else [1, 0, middle, last]
        value = lambda n: sum(c * n ** (len(shape) - 1 - i) for i, c in enumerate(shape))  # noqa: B023, E731
        # Divisible by m means divisible by each of its primes, so try each prime by itself first
        hits = range(m)
        for prime in (prime for prime in primes if m % prime == 0):
            fits = {n for n in range(prime) if value(n) % prime == 0}
            hits = [n for n in hits if n % prime in fits]
        if last != 0 and len(hits) >= 1 + (step > 0):
            break
    top = rng.randint(2 * m, 12 * m + 200)
    return (
        f"For how many whole numbers $n$ from $1$ to ${top}$ is ${poly(shape, 'n')}$ divisible by ${m}$?",
        sum(1 for start in hits for n in range(start, top + 1, m) if n >= 1),
    )


@recipe("smallest_multiplier", "Numbers", 8, 10, seconds=(190, 240, 270))
def smallest_multiplier(rng, step):
    low, high = ((30, 100), (100, 400), (400, 1500))[step]
    while True:
        m, a = rng.randint(low, high), rng.randint(7, 90)
        if gcd(a, m) == 1:
            break
    left = rng.randint(1, min(m - 1, 60))
    return (
        f"What is the smallest positive whole number $x$ for which ${a}x$ leaves remainder ${left}$ when divided by ${m}$?",
        left * pow(a, -1, m) % m,
    )


@recipe("tower_of_powers", "Numbers", 9, 10, seconds=(200, 270))
def tower_of_powers(rng, step):
    a, b, c = rng.randint(2, 20), rng.randint(2, 9), rng.randint(3, 9)
    m = rng.randint(7, 40) if step == 0 else rng.randint(40, 200)
    return f"What is the remainder when ${a}^{{{b}^{{{c}}}}}$ is divided by ${m}$?", pow(a, b**c, m)


@recipe("choices_not_divisible", "Counting", 9, 10, seconds=(210, 250))
def choices_not_divisible(rng, step):
    prime = rng.choice((2, 3, 5, 7))
    number = rng.randint(30, 400) if step == 0 else rng.randint(400, 6000)
    ways, rest = 1, number
    while rest:
        ways *= rest % prime + 1
        rest //= prime
    return (
        rf"How many of the numbers $\binom{{{number}}}{{0}}, \binom{{{number}}}{{1}}, \dots, \binom{{{number}}}{{{number}}}$ are not divisible by ${prime}$?",
        ways,
    )


def _divisor_table(top: int) -> list[int]:
    table = [0] * (top + 1)
    for d in range(1, top + 1):
        for n in range(d, top + 1, d):
            table[n] += 1
    return table


DIVISOR_TABLE = _divisor_table(2000)


@recipe("exactly_this_many_divisors", "Numbers", 9, 10, seconds=(150, 210))
def exactly_this_many_divisors(rng, step):
    while True:
        top = rng.randint(60, 400) if step == 0 else rng.randint(400, 2000)
        number = rng.randint(3, 10) if step == 0 else rng.randint(3, 16)
        ways = DIVISOR_TABLE[1 : top + 1].count(number)
        if 2 <= ways <= 25:
            return f"How many whole numbers from $1$ to ${top}$ have exactly ${number}$ positive divisors?", ways


@recipe("subsets_by_sum", "Counting", 9, 10, seconds=(210, 300))
def subsets_by_sum(rng, step):
    size = rng.randint(6, 14) if step == 0 else rng.randint(10, 17)
    m = rng.randint(3, 5 + 2 * step)
    left = rng.randint(0, m - 1)
    ways = [1] + [0] * (m - 1)
    for number in range(1, size + 1):
        ways = [ways[r] + ways[(r - number) % m] for r in range(m)]
    rule = f"divisible by ${m}$" if left == 0 else f"that leaves remainder ${left}$ when divided by ${m}$"
    note = " Count the empty subset, whose sum is $0$." if left == 0 else ""
    return rf"How many subsets of $\{{1, 2, 3, \dots, {size}\}}$ have a sum {rule}?{note}", ways[left]


@recipe("pairs_of_squares", "Numbers", 9, 10, seconds=(220, 270))
def pairs_of_squares(rng, step):
    m, top = rng.randint(3, 13), rng.randint(20, 100) if step == 0 else rng.randint(100, 250)
    plus = rng.choice((1, 1, 2, 3))
    many = [0] * m
    for n in range(1, top + 1):
        many[n * n % m] += 1
    size = "" if plus == 1 else plus
    ways = 0
    while ways == 0:
        left = rng.randint(0, m - 1)
        ways = sum(many[r] * many[s] for r in range(m) for s in range(m) if (r + plus * s) % m == left)
    return (
        rf"For how many ordered pairs $(a, b)$ of whole numbers with $1 \le a, b \le {top}$ does $a^2 + {size}b^2$ leave remainder ${left}$ when divided by ${m}$?",
        ways,
    )


@recipe("pairs_by_common_factor", "Numbers", 9, 10, seconds=(240, 280))
def pairs_by_common_factor(rng, step):
    shared, most = rng.randint(2, 30), rng.randint(7, 14) if step == 0 else rng.randint(14, 24)
    top = shared * most + rng.randint(0, shared - 1)
    return (
        rf"How many ordered pairs $(a, b)$ of whole numbers with $1 \le a, b \le {top}$ have greatest common factor exactly ${shared}$?",
        2 * sum(totient(n) for n in range(1, most + 1)) - 1,
    )


@recipe("multiples_without_a_digit", "Counting", 9, 10, seconds=(220, 300))
def multiples_without_a_digit(rng, step):
    digit = str(rng.randint(0, 9))
    if step == 0:
        # Short enough to write them all down
        m = rng.randint(11, 60)
        top = m * rng.randint(12, 30) + rng.randint(0, m - 1)
    else:
        # Too many to write down, but the last two digits decide it
        m, top = rng.choice((2, 4, 5, 20, 25, 50)), rng.randint(2500, 9999)
        if digit == "0" and m in (20, 50):
            digit = "1"
    return (
        f"How many multiples of ${m}$ from $1$ to ${top}$ do not contain the digit ${digit}$?",
        sum(digit not in str(n) for n in range(m, top + 1, m)),
    )


@recipe("triples_with_a_multiple", "Numbers", 10, 10, seconds=(240,))
def triples_with_a_multiple(rng, step):
    number = rich_number(rng, 12, 4000, 6)
    ways = 1
    for power in factors(number).values():
        ways *= (power + 1) ** 3 - power**3
    return f"How many ordered triples $(a, b, c)$ of positive whole numbers have least common multiple ${number}$?", ways


@recipe("sum_of_common_factors", "Numbers", 9, 10, seconds=(240, 270))
def sum_of_common_factors(rng, step):
    number = rich_number(rng, 24, 900 + 600 * step, 6)
    return (
        rf"For each whole number $k$ from $1$ to ${number}$, write down the greatest common factor of $k$ and ${number}$. What do these numbers add up to?",
        sum(d * totient(number // d) for d in range(1, number + 1) if number % d == 0),
    )


@recipe("right_triangles_with_a_side", "Geometry", 9, 10, seconds=(240, 300))
def right_triangles_with_a_side(rng, step):
    while True:
        leg = rng.randint(12, 600) if step == 0 else rng.randint(400, 3000)
        ways = square_differences(leg * leg)
        if step == 0 and len(ways) >= 3:
            return (
                f"A right triangle has whole-number sides, and one of its two shorter sides is ${leg}$. What is the shortest its longest side can be?",
                ways[-1],
            )
        if step == 1 and len(ways) >= 4:
            return (
                f"How many right triangles with whole-number sides have ${leg}$ as one of the two shorter sides?",
                len(ways),
            )
