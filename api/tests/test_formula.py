# tests/test_formula.py
"""The locked-down calculator: it gets formulas right, and refuses everything else."""

import time
from fractions import Fraction

import pytest

from app.formula import FormulaError, work_out


@pytest.mark.parametrize(
    ("formula", "value"),
    [
        ("2 + 3 * 4 - 7 // 2", 11),
        ("1/3 + 1/6", Fraction(1, 2)),
        ("sum(1 for n in range(1, 1001) if (n*n + n + 1) % 91 == 0)", 44),
        ("len([1 for a in range(1, 30) for b in range(a, 30) if a*a + b*b == 25])", 1),
        ("sum(1 for d in divisors(360))", 24),
        ("sum(1 for a, b in product(range(1, 7), range(1, 7)) if a + b == 7) / 36", Fraction(1, 6)),
        ("len({a * b for a in range(1, 5) for b in range(1, 5)})", 9),
        ("max(n for n in range(1, 100) if is_prime(n))", 97),
        ("min([n for n in range(1, 500) if n % 7 == 3 and n % 11 == 5])", 38),
        ("comb(10, 3) + factorial(5) + gcd(12, 18) + lcm(4, 6)", 258),
        ("pow(3, 1000, 7)", pow(3, 1000, 7)),
        ("sum(1 for n in range(1, 101) if 7 in digits(n))", 19),
        ("sum(1 for p in permutations([1, 2, 3, 4]) if p[0] < p[1])", 12),
        ("sum(1 for c in combinations(range(1, 11), 3) if sum(c) % 3 == 0)", 42),
        ("5 if 1 < 2 < 3 else 6", 5),
        ("ceil(7/2) + len(list(range(4)))", 8),
        # Words of 7 letters from BALLOON without LL or OO, with numbers for letters
        ("len({w for w in permutations([1, 2, 3, 3, 4, 4, 5]) if all(w[i] != w[i+1] for i in range(6))})", 660),
        ("2 ** -2", Fraction(1, 4)),
    ],
)
def test_it_works_out_formulas(formula, value):
    assert work_out(formula) == value


@pytest.mark.parametrize(
    "formula",
    [
        "__import__('os').system('echo hacked')",
        "().__class__.__bases__[0].__subclasses__()",
        "open('api/.env').read()",
        "eval('1+1')",
        "exec('x=1')",
        "(lambda: 1)()",
        "[x for x in (1).__class__.__mro__]",
        "range.__self__",
        "sum(range(5), start=2)",
        "sum(*[[1, 2]])",
        "'a' * 5",
        "f'{1}'",
        "(y := 5)",
        "print(1)",
        "globals()",
        "unknown + 1",
        "1.5 + 1",
        "1; 2",
        "sum",
        "[1, 2]",
        "sum(range for range in divisors(6))",
        "1 / 0",
        "digits(5)[9]",
        "",
    ],
)
def test_it_refuses_everything_else(formula):
    with pytest.raises(FormulaError):
        work_out(formula)


@pytest.mark.parametrize(
    "formula",
    [
        "9 ** 9 ** 9 ** 9",
        "sum(1 for a in range(10**9))",
        "sum(1 for a in range(10**4) for b in range(10**4))",
        "len(range(10**12))",
        "factorial(10**8)",
        "comb(10**9, 10**8)",
        "2 ** 10**10",
        "[0 for a in range(10**9)]",
        "sum(1 for p in permutations(range(50)))",
        "len(list(range(10**9)))",
        "prod(n for n in range(1, 10**6))",
        "divisors(10**30)",
        "all(is_prime(n) or True for n in range(10**9, 2 * 10**9))",
        "sum(factorial(1500) % 7 for a in range(10**6))",
        "sum((2**9900) * (3**6200) % 7 for a in range(10**6))",
        "10**9 in (n for n in range(2 * 10**9))",
        "sum(1 for a in product(range(9), range(9), range(9), range(9), range(9), range(9), range(9), range(9)))",
        "-" * 500 + "1",
        "(" * 300 + "1" + ")" * 300,
        "sum(sum(n for n in range(2000)) for m in range(10**7))",
    ],
)
def test_heavy_formulas_stop_quickly(formula):
    start = time.perf_counter()
    with pytest.raises(FormulaError):
        work_out(formula)
    assert time.perf_counter() - start < 8
