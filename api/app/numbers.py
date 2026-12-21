# api/app/numbers.py
"""Reads the numbers people type, and writes numbers the way people like to read them.
Everything is exact: 0.75 and 3/4 are the same number, and 0.33 is not a third."""

import re
from fractions import Fraction

MAX_LENGTH = 40
# Written as text by hand on purpose: Python would also accept things like 1e999999999,
# which would freeze the server
_WHOLE = re.compile(r"[0-9]{1,30}")
_GROUPED = re.compile(r"[0-9]{1,3}(,[0-9]{3})+")
_DECIMAL = re.compile(r"[0-9]{0,30}\.[0-9]{1,30}|[0-9]{1,30}\.")
_FRACTION = re.compile(r"([0-9]{1,30})\s*/\s*([0-9]{1,30})")
_MIXED = re.compile(r"([0-9]{1,30})\s+([0-9]{1,30})\s*/\s*([0-9]{1,30})")


def read_number(text: str) -> Fraction | None:
    """ "12", "-3", "3/4", "1 1/2", "0.75" or "1,250" as an exact number. None if it isn't one."""
    if len(text) > MAX_LENGTH:
        return None
    # People may type or paste a longer dash as a minus sign
    text = text.strip().replace("\u2212", "-").replace("\u2013", "-")
    sign = 1
    if text[:1] in ("-", "+"):
        sign = -1 if text[0] == "-" else 1
        text = text[1:].strip()

    if _WHOLE.fullmatch(text) or _GROUPED.fullmatch(text):
        return sign * Fraction(int(text.replace(",", "")))
    if _DECIMAL.fullmatch(text):
        whole, _, part = text.partition(".")
        return sign * Fraction(int((whole + part) or "0"), 10 ** len(part))
    if match := _FRACTION.fullmatch(text):
        top, bottom = int(match[1]), int(match[2])
        return sign * Fraction(top, bottom) if bottom else None
    if match := _MIXED.fullmatch(text):
        whole, top, bottom = int(match[1]), int(match[2]), int(match[3])
        return sign * (whole + Fraction(top, bottom)) if bottom else None
    return None


def write_number(value: Fraction | int) -> str:
    """12, 0.5 or 3/7: a decimal when it ends within two places, otherwise a fraction."""
    value = Fraction(value)
    if value.denominator == 1:
        return str(value.numerator)
    if 100 % value.denominator == 0:
        sign = "-" if value < 0 else ""
        hundredths = abs(value.numerator) * (100 // value.denominator)
        return f"{sign}{hundredths // 100}.{hundredths % 100:02d}".rstrip("0")
    return f"{value.numerator}/{value.denominator}"
