# tests/brute.py
"""A second way to solve every recipe. Each solver sees only the question's text, like a player, and
works it out by counting, trying or drawing, not with the recipe's own formula.
Whole answers and fractions are exact. A solver that measures returns a float, compared very closely."""

import re
from fractions import Fraction as F
from itertools import combinations, permutations, product
from math import gcd, hypot, isqrt, sqrt

# Solvers that need more work per question, so the tests try fewer of these
SLOW = {"pairs_by_common_factor", "pairs_of_squares", "pick_a_team", "triples_with_a_multiple", "arrange_digits", "balls_from_a_bag", "count_solutions", "exactly_this_many_divisors"}


def maths(text):
    return re.findall(r"\$([^$]*)\$", text)


def ints(text):
    return [int(n) for n in re.findall(r"-?\d+", text)]


def calc(expression, **letters):
    """The value of a piece of written maths, like "x^{2} - 3x + 2" with x=5"""
    code = re.sub(r"\\frac\{([^{}]*)\}\{([^{}]*)\}", r"(F(\1)/F(\2))", expression)
    code = code.replace(r"\times", "*").replace(r"\cdot", "*").replace("^", "**").replace("{", "(").replace("}", ")")
    code = re.sub(r"(\d|\))\s*(?=[a-zA-Z(])", r"\1*", code)
    return eval(code, {"F": F, **letters})  # noqa: S307  (only our own recipes' text gets here)


def line_root(expression):
    """Where a straight line crosses zero: two points are enough."""
    left, right = expression.split("=")
    height = lambda x: F(calc(left, x=F(x)) - calc(right, x=F(x)))
    return -height(0) / (height(1) - height(0))


def divisors(n):
    return [d for d in range(1, n + 1) if n % d == 0]


def digits_to_number(digits, base):
    return sum(int(d) * base**i for i, d in enumerate(reversed(str(digits))))


def number_to_digits(number, base):
    place = 1
    while base ** place <= number:
        place += 1
    for guess in product(range(base), repeat=place):
        if sum(d * base**i for i, d in enumerate(reversed(guess))) == number:
            return int("".join(map(str, guess)))


# ---------- Easy ----------


def percent_of(t):
    p, whole = ints(t)
    return whole * F(p, 100)


def linear_equation(t):
    return line_root(maths(t)[0])


def order_of_operations(t):
    return calc(maths(t)[0])


fraction_sum = order_of_operations


def triangle_angles(t):
    n = ints(t)
    return 180 - n[0] - n[1] if "third" in t else max(n) * F(180, sum(n))


def rectangle(t):
    first, around = ints(t)
    if "longer" in t:
        return next(w * (w + first) for w in range(1, 500) if 2 * (2 * w + first) == around)
    return next(w * first for w in range(1, 500) if 2 * (w + first) == around)


def common_factor(t):
    n = ints(t)
    if "multiple" in t:
        return next(k for k in range(max(n), 10**7, max(n)) if all(k % m == 0 for m in n))
    return max(d for d in range(1, min(n) + 1) if all(m % d == 0 for m in n))


def sequence_term(t):
    n = ints(t)
    if "dots" in t:
        value = n[0]
        for _ in range(n[4] - 1):
            value += n[1] - n[0]
        return value
    low, at_low, high, at_high, place = n
    return at_low + F(at_high - at_low, high - low) * (place - low)


def speed(t):
    n = ints(t)
    if "car" in t:
        return F(n[0], n[1]) * n[2]
    if "cyclist" in t:
        return n[0] / F(n[1], 60)
    return 2 * 5040 / (F(5040, n[0]) + F(5040, n[1]))


def ratio_share(t):
    total, *parts = ints(t)
    shares = [F(total * p, sum(parts)) for p in parts]
    return shares[0] if len(parts) == 2 else max(shares) - min(shares)


def average(t):
    n = ints(t)
    return 5 * n[0] - sum(n[1:]) if "fifth" in t else F(sum(n), len(n))


def percent_change(t):
    n = ints(t)
    if "discount" in t:
        return next(p for p in range(1, 10000) if p - F(p * n[0], 100) == n[1])
    price = n[0] + F(n[0] * n[1], 100)
    return price - price * F(n[2], 100) if len(n) == 3 else price


def equation_pair(t):
    rules = [m.split("=") for m in maths(t) if "=" in m]
    letters = "xyz" if len(rules) == 3 else "xy"
    # How much each rule grows with each letter, read off by trying 1 for one letter and 0 for the rest
    sizes = [[calc(left, **{name: int(name == one) for name in letters}) for one in letters] for left, _ in rules]
    ends = [int(right) for _, right in rules]
    for point in product(range(-7, 82 if len(letters) == 2 else 15), repeat=len(letters)):
        if all(sum(size * value for size, value in zip(row, point)) == end for row, end in zip(sizes, ends)):
            return point[0] if "What is $x$" in t else sum(point) if len(letters) == 2 else point[0] * point[1] * point[2]


def similar_shapes(t):
    n = ints(t)
    if "pole" in t:
        return F(n[0], n[1]) * n[2]
    return next(F(k, 12) for k in range(1, 12 * 500) if F(k, 12) ** 2 * n[0] == n[2] ** 2 * n[1])


def quadratic(t):
    left = maths(t)[0].split("=")[0]
    first = int(re.match(r"\d*", left)[0] or 1)
    return max(F(k, first) for k in range(-35 * first, 35 * first + 1) if calc(left, x=F(k, first)) == 0)


def work_together(t):
    n = ints(t)
    if "drain" in t:
        return 1 / (F(1, n[0]) + F(1, n[1]) - F(1, n[2]))
    return 1 / (F(1, n[0]) + F(1, n[1])) if "both open" in t else 1 / (F(1, n[0]) - F(1, n[1]))


def right_triangle(t):
    n = ints(t)
    if "two shorter" in t:
        return hypot(*n)
    if "right" in t:
        return sqrt(n[0] ** 2 - n[1] ** 2)
    return n[1] / 2 * sqrt(n[0] ** 2 - (n[1] / 2) ** 2)


def number_bases(t):
    n = ints(t)
    if "ordinary base ten" in t:
        return digits_to_number(n[0], n[1])
    if "ordinary number" in t:
        return number_to_digits(n[0], n[1])
    return number_to_digits(digits_to_number(n[0], n[1]) + digits_to_number(n[2], n[1]), n[1])


def last_digit(t):
    return calc(maths(t)[0]) % 10


def functions(t):
    m = maths(t)
    f = lambda x: calc(m[0].split("=")[1], x=F(x))
    if "g(x)" in t:
        return f(calc(m[1].split("=")[1], x=ints(m[2])[0]))
    end = ints(m[2])[0]
    return -(f(f(0)) - end) / (f(f(1)) - f(f(0)))


def long_sum(t):
    n = ints(t)
    if "dots" in t:
        return sum(range(n[0], n[3] + 1, n[1] - n[0]))
    if "not multiples" in t:
        return sum(k for k in range(n[0], n[1] + 1) if k % n[2])
    return sum(range(n[0], n[1] + 1))


def two_dice(t):
    a, b, _, goal = ints(t)
    fits = (lambda i, j: i * j <= goal) if "multiplying" in t else (lambda i, j: i + j >= goal) if "or more" in t else (lambda i, j: i + j == goal)
    return sum(F(1, a * b) for i in range(1, a + 1) for j in range(1, b + 1) if fits(i, j))


# ---------- Medium ----------


def count_divisors(t):
    n = ints(t)
    return sum(n[0] % d == 0 and (len(n) == 1 or d % n[1] == 0) for d in range(1, n[0] + 1))


def count_multiples(t):
    _, top, *by = ints(t)
    sets = [set(range(k, top + 1, k)) for k in by]
    if "or by" in t:
        return len(sets[0] | sets[1])
    if "but not" in t:
        return len(sets[0] - sets[1])
    if "any of" in t:
        return top - len(set.union(*sets))
    return len([k for k in set.union(*sets) if sum(k in s for s in sets) == 1])


def remainder_of_a_polynomial(t):
    m = maths(t)
    root = lambda piece: line_root(f"{piece} = 0")
    if m[0].startswith("x^{3}"):
        return calc(m[0], x=root(m[1]))
    if "a + b" in t:
        p, r, q, s = root(m[1]), int(m[2]), root(m[3]), int(m[4])
        return next(a + b for a in range(-9, 10) for b in range(-9, 10) if p * p + a * p + b == r and q * q + a * q + b == s)
    r, p, s, q, n = int(m[0]), root(m[1]), int(m[2]), root(m[3]), ints(m[-1])[0]
    return r + F(s - r) / (q - p) * (n - p)


def follow_the_rule(t):
    m = [piece.replace("a_{n+1}", "Q").replace("a_n", "P") for piece in maths(t)]
    place = ints(m[-1])[0]
    terms = [ints(piece)[1] for piece in m if re.match(r"a_[12] =", piece)]
    rule = m[-2].split("=")[1]
    while len(terms) < place:
        terms.append(calc(rule, P=terms[-1] if len(terms) == 1 or "Q" not in rule else terms[-2], Q=terms[-1], n=len(terms)))
    return terms[place - 1]


def geometric_sum(t):
    if "never ends" in t:
        first, ratio = calc(maths(t)[0]), float(calc(maths(t)[1]))
        return sum(first * ratio**k for k in range(3000))
    ratio, first, _, _, last = ints(t)
    total = value = first
    while value < last:
        value *= ratio
        total += value
    return total


def balls_from_a_bag(t):
    bag = "".join(colour * number for colour, number in zip("rbg", ints(t)))
    draws = list(combinations(bag, 3 if "three" in t else 2))
    kinds = 1 if "both" in t else 2 if "exactly two" in t or "two without" in t else 3
    return F(sum(len(set(d)) == kinds and (kinds > 1 or d[0] == "r") for d in draws), len(draws))


def arrange_digits(t):
    digits = [int(n) for n in maths(t.split("exactly once")[0])]
    made = set(permutations(digits))
    return sum(p[0] != 0 and ("even" not in t or p[-1] % 2 == 0) for p in made)


def pick_a_team(t):
    n = ints(t)
    club = "g" * n[0] + "b" * n[1]
    if "at least" in t:
        return sum(team.count("g") >= n[3] for team in combinations(club, n[2]))
    return sum(team.count("g") == n[2] for team in combinations(club, n[2] + n[3]))


def triangle_from_corners(t):
    x1, y1, x2, y2, x3, y3 = ints(t)
    a, b, c = hypot(x1 - x2, y1 - y2), hypot(x2 - x3, y2 - y3), hypot(x3 - x1, y3 - y1)
    half = (a + b + c) / 2
    return sqrt(max(half * (half - a) * (half - b) * (half - c), 0))


def box(t):
    n = ints(t)
    if "volume" in t:
        return next(a * b * c for a in range(1, 30) for b in range(1, 30) if a * b == n[0] for c in range(1, 30) if a * c == n[1] and b * c == n[2])
    edges, area = n[1] // 4, n[3]
    return next(a * a + b * b + (edges - a - b) ** 2 for a in range(1, 30) for b in range(1, 30) if 2 * (a * b + (a + b) * (edges - a - b)) == area)


def mixture(t):
    n = ints(t)
    if "juice" in t:
        return 100 * (n[0] * F(n[1], 100) + n[2] * F(n[3], 100)) / (n[0] + n[2])
    return n[0] * F(n[1], 100) / F(n[2], 100) - n[0]


def sums_of_solutions(t):
    left = maths(t)[2].split("=")[0]
    c = calc(left, x=0)
    b = calc(left, x=1) - 1 - c
    r, s = (-b + sqrt(b * b - 4 * c)) / 2, (-b - sqrt(b * b - 4 * c)) / 2
    goal = maths(t)[-1]
    return r / s + s / r if "frac" in goal else calc(goal, r=r, s=s)


def remainder_of_a_power(t):
    left = 0
    for base, power in re.findall(r"(\d+)\^\{(\d+)\}", t):
        value = 1
        for _ in range(int(power)):
            value = value * int(base) % ints(t)[-1]
        left += value
    return left % ints(t)[-1]


def numbers_with_a_digit(t):
    low, high, digit = ints(t)
    if "at least once" in t:
        return high - low + 1 - sum(str(digit) not in list(str(n)) for n in range(low, high + 1))
    return "".join(map(str, range(low, high + 1))).count(str(digit))


def sum_that_collapses(t):
    n = ints(t.replace(r"\frac{1}", ""))
    gap = n[1] - n[0]
    return sum(F(1, k * (k + gap)) for k in range(n[0], n[-1], gap))


def inside_a_factorial(t):
    n = ints(t)
    prime, top = (5, n[0]) if "zeros" in t else (n[0], n[1])
    found = 0
    for k in range(1, top + 1):
        while k % prime == 0:
            k //= prime
            found += 1
    return found


def no_shared_factor(t):
    _, top, number, *_ = ints(t)
    free = [k for k in range(1, top + 1) if not any(k % d == 0 and number % d == 0 for d in range(2, min(k, number) + 1))]
    return sum(free) if "sum" in t else len(free)


def matching_remainders(t):
    n = ints(t)
    below = n.pop(0) if "below" in t else None
    rules = list(zip(n[1::2], n[::2]))
    tries = range(1, 10**6) if below is None else range(below - 1, 0, -1)
    return next(k for k in tries if all(k % m == r for m, r in rules))


def unfair_coin(t):
    chances = [calc(m) for m in maths(t) if "frac" in m]
    if len(chances) == 2:
        p, q, still, win = float(chances[0]), float(chances[1]), 1.0, 0.0
        for _ in range(3000):
            win += still * p
            still *= (1 - p) * (1 - q)
        return win
    if "tail" in t:
        chances = [1 - chances[0]]
    flips, heads = ints(t)[-2:]
    total = F(0)
    for run in product((0, 1), repeat=flips):
        if sum(run) == heads or ("at least" in t and sum(run) > heads):
            chance = F(1)
            for side in run:
                chance *= chances[0] if side else 1 - chances[0]
            total += chance
    return total


def count_solutions(t):
    left, total = maths(t)[0].split("=")
    letters = [name.strip() for name in left.split("+")]
    every = re.search(r"that are \$(\d+)\$ or more", t)
    low, high = [int(every[1]) if every else 0] * len(letters), [int(total)] * len(letters)
    for i, name in enumerate(letters):
        if found := re.search(rf"\${name} \\ge (\d+)\$", t):
            low[i] = int(found[1])
        if found := re.search(rf"\\le {name} \\le (\d+)", t):
            high[i] = int(found[1])
    ways = {0: 1}
    for a, b in zip(low, high):
        after = {}
        for made, count in ways.items():
            for value in range(a, b + 1):
                after[made + value] = after.get(made + value, 0) + count
        ways = after
    return ways.get(int(total), 0)


def triangle_from_sides(t):
    a, b, c = ints(t)[:3]
    x = F(a * a + b * b - c * c, 2 * a)
    square = b * b - x * x
    height = F(isqrt(square.numerator), isqrt(square.denominator))
    assert height * height == square
    if "area" in t:
        return a * height / 2
    return a * height / (a + b + c) if "circle" in t else height


def points_on_a_line(t):
    n = ints(t)
    if "segment" in t:
        x1, y1, x2, y2 = n
        return sum((y2 - y1) * (x - x1) % (x2 - x1) == 0 for x in range(min(x1, x2), max(x1, x2) + 1))
    return sum(n[0] * x + n[1] * y == n[2] for x in range(n[2] // n[0] + 1) for y in range(n[2] // n[1] + 1))


def sum_of_divisors(t):
    parts = divisors(ints(t)[0])
    if "frac" in t:
        return sum(F(1, d) for d in parts)
    return sum(d for d in parts if "even" not in t or d % 2 == 0)


# ---------- Hard ----------


def pairs_on_a_line(t):
    rule = next(m for m in maths(t) if "=" in m)
    *coins, top = ints(rule.replace("+", " "))
    ways = {0: 1}
    for coin in coins:
        after = {}
        for made, count in ways.items():
            for amount in range(made + coin, top + 1, coin):
                after[amount] = after.get(amount, 0) + count
        ways = after
    return ways.get(top, 0)


def walk_on_a_grid(t):
    _, _, w, h, _, _, *points = ints(t)
    closed = set(zip(points[::2], points[1::2]))
    ways = {(0, 0): 1}
    for x in range(w + 1):
        for y in range(h + 1):
            if (x, y) != (0, 0):
                ways[x, y] = 0 if (x, y) in closed else ways.get((x - 1, y), 0) + ways.get((x, y - 1), 0)
    return ways[w, h]


def difference_of_squares(t):
    number = ints(maths(t)[2])[-1]
    return sum(isqrt(b * b + number) for b in range(1, number // 2 + 1) if isqrt(b * b + number) ** 2 == b * b + number)


def ways_to_pay(t):
    *coins, top = ints(t)
    least = 1 if "at least once" in t else 0
    count = lambda left, kinds: (left == 0) if not kinds else sum(count(left - kinds[0] * k, kinds[1:]) for k in range(least, left // kinds[0] + 1))
    return count(top, coins)


def two_unit_fractions(t):
    n = ints(t)[-1]
    small = sum(n * x % (x - n) == 0 for x in range(n + 1, 2 * n))
    return small if "x < y" in t else 2 * small + 1


def pairs_with_a_multiple(t):
    n = ints(t)
    parts = divisors(n[-1])
    pairs = [(a, b) for a in parts for b in parts if a * b // gcd(a, b) == n[-1]]
    return len(pairs) if len(n) == 1 else min(a + b for a, b in pairs if gcd(a, b) == n[0])


def numbers_in_a_row(t):
    # The first start that works is the smallest, so its row is the longest
    number, start, total, end = ints(t)[0], 1, 0, 0
    while start <= number // 2 + 1:
        while total < number:
            end += 1
            total += end
        if total == number and end > start:
            return start
        total -= start
        start += 1


def three_factors(t):
    number = ints(maths(t)[-1])[0]
    parts = divisors(number)
    found = [(a, b, number // (a * b)) for a in parts for b in parts if number % (a * b) == 0]
    return len(found) if "ordered" in t else len({tuple(sorted(f)) for f in found})


def line_inside_a_triangle(t):
    a, b, c = ints(t)[:3]
    x = (a * a + c * c - b * b) / (2 * a)
    y2 = c * c - x * x
    foot = a / 2 if "middle" in t else a * c / (b + c)
    return (x - foot) ** 2 + y2


def points_inside_a_triangle(t):
    _, _, x1, y1, x2, y2 = ints(t)
    side = lambda ax, ay, bx, by, x, y: (bx - ax) * (y - ay) - (by - ay) * (x - ax)
    found = 0
    for x in range(max(x1, x2) + 1):
        for y in range(max(y1, y2) + 1):
            signs = [side(0, 0, x1, y1, x, y), side(x1, y1, x2, y2, x, y), side(x2, y2, 0, 0, x, y)]
            found += all(s > 0 for s in signs) or all(s < 0 for s in signs)
    return found


def remainder_far_along(t):
    m = [piece.replace("a_{n+1}", "Q").replace("a_n", "P") for piece in maths(t)]
    a, b = ints(m[0])[1], ints(m[1])[1]
    p, q = calc(m[2].split("=")[1], Q=1, P=0), calc(m[2].split("=")[1], Q=0, P=1)
    for _ in range(ints(m[3])[0] - 1):
        a, b = b, p * b + q * a
    return a % int(m[4])


def when_does_it_divide(t):
    m = maths(t)
    code = m[3].replace("^{", "**(").replace("}", ")")
    code = compile(re.sub(r"(\d)n", r"\1*n", code), "rule", "eval")
    return sum(eval(code, {"n": n}) % int(m[4]) == 0 for n in range(int(m[1]), int(m[2]) + 1))  # noqa: S307


def smallest_multiplier(t):
    a, left, m = ints(t)
    return next(x for x in range(1, m + 1) if a * x % m == left)


def tower_of_powers(t):
    a, b, c, m = ints(t)
    for _ in range(c):
        value = 1
        for _ in range(b):
            value = value * a % m
        a = value
    return a % m


def choices_not_divisible(t):
    number, prime = ints(t)[0], ints(t)[-1]
    inside, total = [0], 0
    for k in range(1, number + 1):
        while k % prime == 0:
            k //= prime
            total += 1
        inside.append(total)
    return sum(inside[k] + inside[number - k] == inside[number] for k in range(number + 1))


def exactly_this_many_divisors(t):
    _, top, number = ints(t)
    return sum(2 * sum(n % d == 0 for d in range(1, isqrt(n) + 1)) - (isqrt(n) ** 2 == n) == number for n in range(1, top + 1))


def subsets_by_sum(t):
    n = ints(t)
    size = n[3]
    left, m = (0, n[4]) if "divisible" in t else (n[4], n[5])
    ways = [1] + [0] * (size * (size + 1) // 2)
    for number in range(1, size + 1):
        for total in range(len(ways) - 1, number - 1, -1):
            ways[total] += ways[total - number]
    return sum(ways[left::m])


def pairs_of_squares(t):
    m = maths(t)
    top, (left, by) = ints(m[1])[-1], (int(m[3]), int(m[4]))
    plus = calc(m[2], a=0, b=1)
    return sum((a * a + plus * b * b) % by == left for a in range(1, top + 1) for b in range(1, top + 1))


def pairs_by_common_factor(t):
    _, top, shared = ints(t)
    return sum(gcd(a, b) == shared for a in range(1, top + 1) for b in range(1, top + 1))


def multiples_without_a_digit(t):
    m, low, top, digit = ints(t)
    return len([n for n in range(low, top + 1) if n % m == 0 and str(n).count(str(digit)) == 0])


def triples_with_a_multiple(t):
    number = ints(t)[-1]
    parts, ways = divisors(number), {1: 1}
    for _ in range(3):
        after = {}
        for made, count in ways.items():
            for d in parts:
                both = made * d // gcd(made, d)
                after[both] = after.get(both, 0) + count
        ways = after
    return ways[number]


def sum_of_common_factors(t):
    number = ints(t)[1]
    return sum(gcd(k, number) for k in range(1, number + 1))


def right_triangles_with_a_side(t):
    leg = ints(t)[0]
    # The longest side is some whole number more than the other short side
    longest = [(leg * leg - more * more) // (2 * more) + more for more in range(1, leg) if (leg * leg - more * more) % (2 * more) == 0]
    return min(longest) if "shortest" in t else len(longest)
