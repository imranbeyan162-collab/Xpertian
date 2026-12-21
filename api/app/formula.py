# api/app/formula.py
"""A small, locked-down calculator. The AI hands in a formula with every question it writes, like
sum(1 for n in range(1, 101) if n % 7 == 0), and we work it out ourselves to check its answer.

It is not Python: it only knows whole numbers, fractions and the functions listed below. It can't open
files, reach the internet or touch the rest of the app, and it stops when a formula takes too much work."""

import ast
import itertools
import math
import operator
from fractions import Fraction

MAX_LENGTH = 1000
MAX_DEPTH = 40
# How much work one formula may do. This is a few seconds at most.
MAX_WORK = 2_500_000
# Numbers may not grow beyond this many binary digits
MAX_BITS = 20_000
MAX_LIST = 200_000


class FormulaError(Exception):
    """The formula can't be worked out, or isn't allowed."""


class _Budget:
    def __init__(self):
        self.left = MAX_WORK

    def spend(self, work: int) -> None:
        self.left -= max(1, int(work))
        if self.left < 0:
            raise FormulaError("The formula takes too much work.")


def _whole(value) -> int:
    if isinstance(value, Fraction) and value.denominator == 1:
        return value.numerator
    if type(value) not in (int, bool):
        raise FormulaError("A whole number is needed here.")
    return int(value)


def _number(value):
    if type(value) not in (int, bool, Fraction):
        raise FormulaError("A number is needed here.")
    return value


def _bits(value) -> int:
    return value.numerator.bit_length() + value.denominator.bit_length()


def _sized(value):
    if _bits(value) > MAX_BITS:
        raise FormulaError("The numbers get too big.")
    return value


def _power(base, exponent):
    base, exponent = _number(base), _whole(exponent)
    if _bits(base) * abs(exponent) > MAX_BITS:
        raise FormulaError("The numbers get too big.")
    return Fraction(base) ** exponent if exponent < 0 else base**exponent


_BINARY = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: lambda a, b: Fraction(a) / Fraction(b),
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: _power,
}
_COMPARE = {
    ast.Eq: operator.eq,
    ast.NotEq: operator.ne,
    ast.Lt: operator.lt,
    ast.LtE: operator.le,
    ast.Gt: operator.gt,
    ast.GtE: operator.ge,
}


class _Reader:
    """Turns a formula into small steps we wrote ourselves. Anything not listed here is refused."""

    def __init__(self):
        self.budget = _Budget()
        self.functions = {
            "range": self.f_range,
            "sum": lambda items: self.total(items, 0, operator.add),
            "prod": lambda items: self.total(items, 1, operator.mul),
            "len": lambda items: sum(1 for _ in self.walk(items)),
            "min": lambda *items: min(self.several(items)),
            "max": lambda *items: max(self.several(items)),
            "all": lambda items: all(self.walk(items)),
            "any": lambda items: any(self.walk(items)),
            "set": lambda items: frozenset(self.hold(items)),
            "sorted": lambda items: tuple(sorted(self.hold(items))),
            "abs": lambda n: abs(_number(n)),
            "gcd": lambda *n: math.gcd(*(_whole(k) for k in self.several(n))),
            "lcm": lambda *n: _sized(math.lcm(*(_whole(k) for k in self.several(n)))),
            "floor": lambda n: math.floor(_number(n)),
            "ceil": lambda n: math.ceil(_number(n)),
            "list": lambda items: self.hold(items),
            "tuple": lambda items: self.hold(items),
            "isqrt": lambda n: math.isqrt(_whole(n)),
            "pow": self.f_pow,
            "comb": self.f_comb,
            "factorial": self.f_factorial,
            "is_prime": self.f_is_prime,
            "divisors": self.f_divisors,
            "digits": lambda n: tuple(int(d) for d in str(abs(_whole(n)))),
            "Fraction": lambda a, b=1: Fraction(_number(a)) / Fraction(_number(b)),
            "combinations": lambda items, size: self.arrange(itertools.combinations, items, size),
            "permutations": lambda items, size=None: self.arrange(itertools.permutations, items, size),
            "product": self.f_product,
        }

    # ---------- Functions ----------

    def walk(self, items):
        if type(items) in (int, bool, Fraction) or not hasattr(items, "__iter__"):
            raise FormulaError("A list is needed here.")
        for item in items:
            self.budget.spend(1)
            yield item

    def hold(self, items) -> tuple:
        kept = tuple(itertools.islice(self.walk(items), MAX_LIST + 1))
        if len(kept) > MAX_LIST:
            raise FormulaError("The list is too long.")
        return kept

    def several(self, given: tuple) -> tuple:
        """max(3, 5) and max([3, 5]) both work."""
        if len(given) == 1 and type(given[0]) not in (int, bool, Fraction):
            given = self.hold(given[0])
        return tuple(_number(n) for n in given)

    def total(self, items, start, join):
        for item in self.walk(items):
            start = _sized(join(start, _number(item)))
        return start

    def f_range(self, *limits):
        if not 1 <= len(limits) <= 3:
            raise FormulaError("range needs one to three numbers.")
        return range(*(_whole(n) for n in limits))

    def f_pow(self, base, exponent, m=None):
        if m is None:
            return _power(base, exponent)
        base, exponent, m = _whole(base), _whole(exponent), _whole(m)
        if max(_bits(exponent), _bits(m)) > 2000:
            raise FormulaError("The numbers get too big.")
        self.budget.spend(_bits(exponent))
        return pow(base, exponent, m)

    def f_comb(self, n, k):
        n, k = _whole(n), _whole(k)
        if n > 5000 or n < 0 or k < 0:
            raise FormulaError("comb needs smaller numbers.")
        self.budget.spend(min(k, n - k) if k <= n else 1)
        return math.comb(n, k)

    def f_factorial(self, n):
        n = _whole(n)
        if not 0 <= n <= 1500:
            raise FormulaError("factorial needs a smaller number.")
        self.budget.spend(n)
        return math.factorial(n)

    def f_is_prime(self, n):
        n = _whole(n)
        if n > 10**10:
            raise FormulaError("is_prime needs a smaller number.")
        self.budget.spend(math.isqrt(max(n, 0)) // 2)
        return n > 1 and all(n % d for d in range(2, math.isqrt(n) + 1))

    def f_divisors(self, n):
        n = _whole(n)
        if not 1 <= n <= 10**10:
            raise FormulaError("divisors needs a smaller number.")
        self.budget.spend(math.isqrt(n) // 2)
        small = [d for d in range(1, math.isqrt(n) + 1) if n % d == 0]
        return tuple(sorted({*small, *(n // d for d in small)}))

    def arrange(self, how, items, size):
        items = self.hold(items)
        if len(items) > 200:
            raise FormulaError("The list is too long.")
        return how(items) if size is None and how is itertools.permutations else how(items, _whole(size))

    def f_product(self, *lists):
        held = [self.hold(items) for items in lists]
        if not held or len(held) > 8 or sum(map(len, held)) > 20_000:
            raise FormulaError("The list is too long.")
        return itertools.product(*held)

    # ---------- Reading ----------

    def read(self, node, names: frozenset, depth: int = 0):
        """Check one piece of the formula and return a step that works it out.
        names are the letters it may use, like n in "for n in range(10)"."""
        if depth > MAX_DEPTH:
            raise FormulaError("The formula is too deep.")
        go = lambda part, known=names: self.read(part, known, depth + 1)  # noqa: E731

        match node:
            case ast.Constant(value=value) if type(value) in (int, bool):
                _sized(value)
                return lambda env: value
            case ast.Name(id=name) if name in names:
                return lambda env: env[name]
            case ast.UnaryOp(op=op, operand=inner):
                step = go(inner)
                if isinstance(op, ast.USub):
                    return lambda env: -_number(step(env))
                if isinstance(op, ast.Not):
                    return lambda env: not step(env)
            case ast.BinOp(left=left, op=op, right=right) if type(op) in _BINARY:
                act, a, b = _BINARY[type(op)], go(left), go(right)

                def calculate(env):
                    one, other = _number(a(env)), _number(b(env))
                    # Big numbers take longer, so they cost more
                    self.budget.spend((_bits(one) + _bits(other)) >> 9)
                    return _sized(act(one, other))

                return calculate
            case ast.BoolOp(op=op, values=values):
                steps, every = [go(value) for value in values], isinstance(op, ast.And)
                return lambda env: (all if every else any)(step(env) for step in steps)
            case ast.Compare(left=left, ops=ops, comparators=rights):
                steps, tests = [go(left), *map(go, rights)], [self.comparison(op) for op in ops]

                def compare(env):
                    values = [step(env) for step in steps]
                    return all(test(a, b) for test, a, b in zip(tests, values, values[1:]))

                return compare
            case ast.IfExp(test=test, body=body, orelse=other):
                check, yes, no = go(test), go(body), go(other)
                return lambda env: yes(env) if check(env) else no(env)
            case ast.Tuple(elts=parts) | ast.List(elts=parts) | ast.Set(elts=parts):
                steps, box = [go(part) for part in parts], frozenset if isinstance(node, ast.Set) else tuple
                return lambda env: box(step(env) for step in steps)
            case ast.Subscript(value=inner, slice=ast.expr() as place) if not isinstance(place, ast.Slice):
                items, index = go(inner), go(place)

                def pick(env):
                    held = items(env)
                    if type(held) not in (tuple, range):
                        raise FormulaError("Only lists have places.")
                    return held[_whole(index(env))]

                return pick
            case ast.Call(func=ast.Name(id=name), args=given, keywords=[]) if name in self.functions:
                if any(isinstance(part, ast.Starred) for part in given):
                    raise FormulaError("That isn't allowed in a formula.")
                act, steps = self.functions[name], [go(part) for part in given]
                return lambda env: act(*(step(env) for step in steps))
            case ast.GeneratorExp(elt=item, generators=loops) | ast.ListComp(elt=item, generators=loops) | ast.SetComp(elt=item, generators=loops):
                walk = self.loop(item, loops, names, depth)
                if isinstance(node, ast.GeneratorExp):
                    return walk
                box = frozenset if isinstance(node, ast.SetComp) else tuple
                return lambda env: box(self.hold(walk(env)))
        raise FormulaError("That isn't allowed in a formula.")

    def comparison(self, op):
        if type(op) in _COMPARE:
            act = _COMPARE[type(op)]
            return lambda a, b: act(a, b)
        if isinstance(op, (ast.In, ast.NotIn)):
            wanted = isinstance(op, ast.In)

            def inside(item, items):
                if type(items) in (int, bool, Fraction):
                    raise FormulaError("A list is needed here.")
                if type(items) in (tuple, frozenset, range):
                    self.budget.spend(1 if type(items) is not tuple else len(items) // 8)
                    return (item in items) == wanted
                return any(item == other for other in self.walk(items)) == wanted

            return inside
        raise FormulaError("That isn't allowed in a formula.")

    def loop(self, item, loops, names, depth):
        if len(loops) > 5 or any(one.is_async for one in loops):
            raise FormulaError("That isn't allowed in a formula.")
        stages = []
        for one in loops:
            source = self.read(one.iter, names, depth + 1)
            targets = one.target.elts if isinstance(one.target, ast.Tuple) else [one.target]
            if not all(isinstance(target, ast.Name) for target in targets):
                raise FormulaError("That isn't allowed in a formula.")
            letters = [target.id for target in targets]
            if any(letter in self.functions for letter in letters):
                raise FormulaError("That name is taken.")
            names = names | set(letters)
            tests = [self.read(test, names, depth + 1) for test in one.ifs]
            # Every trip round the loop costs as much as the pieces it has to work out
            cost = 1 + sum(1 for test in one.ifs for _ in ast.walk(test)) // 2
            stages.append((source, letters, isinstance(one.target, ast.Tuple), tests, cost))
        result, last_cost = self.read(item, names, depth + 1), sum(1 for _ in ast.walk(item)) // 2

        def run(env, stage=0):
            if stage == len(stages):
                self.budget.spend(last_cost)
                yield result(env)
                return
            source, letters, several, tests, cost = stages[stage]
            for value in self.walk(source(env)):
                self.budget.spend(cost)
                if several:
                    if type(value) is not tuple or len(value) != len(letters):
                        raise FormulaError("The pieces don't match.")
                    inner = env | dict(zip(letters, value))
                else:
                    inner = env | {letters[0]: value}
                if all(test(inner) for test in tests):
                    yield from run(inner, stage + 1)

        return run


def work_out(formula: str) -> Fraction:
    """The exact value of a formula. Raises FormulaError when it isn't allowed, too big or not a number."""
    if len(formula) > MAX_LENGTH:
        raise FormulaError("The formula is too long.")
    try:
        tree = ast.parse(formula.strip(), mode="eval")
        return Fraction(_number(_Reader().read(tree.body, frozenset())({})))
    except FormulaError:
        raise
    except (SyntaxError, ValueError, TypeError, ArithmeticError, IndexError, RecursionError, MemoryError):
        raise FormulaError("The formula can't be worked out.") from None
