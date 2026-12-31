# api/app/recipes/drawing.py
"""A small drawing that goes with a question: lines, arcs and labels, placed so that nothing sits on top of anything else.

Three rules:
- It shows only what the question says, never an extra line that helps.
- It's never exact. rough_angles and rough_ratio change the real sizes a little, so nobody can measure the answer on the
  screen or read it from the numbers we send. The website writes "Not drawn exactly" under it.
- The question can be solved from its text alone, for people who can't see the drawing."""

from itertools import product
from math import atan2, cos, degrees, hypot, log, pi, radians, sin

Spot = tuple[float, float]

# The size of the frame on a phone, in pixels. There has to be room left for the keyboard.
WIDTH, TALLEST = 300, 150
# About how wide one character of a label is, and how high a label is
LETTER, TALL = 8.4, 16
# Everything the website knows how to draw. web/components/figure.tsx has the same list.
KINDS = ("shape", "fill", "line", "dashed", "thin", "circle", "dot", "arc", "label")
# An angle is drawn at least this many degrees wrong
OFF_BY = 4
SMALLEST_ANGLE = 24


# ---------- Sizes that are close, but wrong ----------


def _looks_like(real: float, drawn: float, asked: bool) -> bool:
    """Whether a drawn angle gives the right picture: sharp stays sharp, wide stays wide."""
    if real == 90 and not asked:
        return drawn == 90
    if abs(real - drawn) < OFF_BY or drawn < SMALLEST_ANGLE:
        return False
    if real == 90:
        return True
    return drawn <= 84 if real < 90 else 96 <= drawn <= 172 if real < 180 else drawn >= 188


SHIFTS = [0, *(sign * size for size in (4, 5, 6, 8, 10, 13, 16) for sign in (1, -1))]


def rough_angles(real: list[float], asked: int | None = None) -> list[float] | None:
    """Angles to draw instead of the real ones. They add up to the same, and every one of them is wrong.
    asked is the place of the angle the question asks for. Nothing comes back when there's no good way."""
    # Small changes first. The big ones take long to try, and are only for angles that are hard to draw.
    for largest in (5, 8, 16):
        best, least = None, 1000.0
        for shifts in product([by for by in SHIFTS if abs(by) <= largest], repeat=len(real) - 1):
            shifts = (*shifts, -sum(shifts))
            change = sum(map(abs, shifts))
            if change < least and all(_looks_like(size, size + by, place == asked) for place, (size, by) in enumerate(zip(real, shifts))):
                best, least = [size + by for size, by in zip(real, shifts)], change
        if best:
            return best
    return None


RATIOS = (0.4, 0.48, 0.58, 0.7, 0.84, 1.18, 1.35)


def rough_ratio(high: float, wide: float, most: float = 1.35) -> float:
    """How high to draw something for every 1 it is wide: close to the real shape, but at least 6% wrong.
    most is the highest that still fits. With enough room, what's higher than wide stays higher than wide."""
    real = high / wide
    fitting = [
        ratio
        for ratio in RATIOS
        if ratio <= most and abs(ratio / real - 1) >= 0.06 and (real == 1 or (ratio < 1) == (real < 1 or most < 1))
    ]
    return min(fitting, key=lambda ratio: abs(log(ratio / real)))


def is_far_off(known: list[tuple[float, float]], drawn: float, real: float) -> bool:
    """Whether nobody can find a length with a ruler. known has the sizes that are written in the drawing, each as it's
    drawn and as it really is. With every one of them as the ruler, the asked length comes out at least 5% wrong."""
    return all(abs(size / shown * drawn / real - 1) >= 0.05 for shown, size in known)


# ---------- Drawing ----------


def on_circle(center: Spot, size: float, turned: float) -> Spot:
    """The point this far from the centre, turned this many degrees against the clock from the right."""
    return center[0] + size * cos(radians(turned)), center[1] + size * sin(radians(turned))


def between(one: Spot, two: Spot, share: float = 0.5) -> Spot:
    return one[0] + (two[0] - one[0]) * share, one[1] + (two[1] - one[1]) * share


def _unit(one: Spot, two: Spot) -> Spot:
    length = hypot(two[0] - one[0], two[1] - one[1]) or 1
    return (two[0] - one[0]) / length, (two[1] - one[1]) / length


def _reach(text: str, way: Spot) -> float:
    """How far a label sticks out from its middle in this direction."""
    return abs(way[0]) * len(text) * LETTER / 2 + abs(way[1]) * TALL / 2


def _spot_in_angle(text: str, start: float, turned: float, size: float) -> Spot:
    """Where to write in an angle, seen from its corner: as close as possible, but outside the arc and clear of both sides.
    The middle of the angle is best. A wide label often fits closer to one of the sides."""
    best, least = (0.0, 0.0), 1e9
    for share in (0.5, 0.4, 0.6, 0.3, 0.7, 0.22, 0.78, 0.15, 0.85):
        way = start + turned * share
        x, y = cos(way), -sin(way)
        far = size
        while hypot(max(abs(far * x) - len(text) * LETTER / 2, 0), max(abs(far * y) - TALL / 2, 0)) < size + 3:
            far += 1
        for side, away in ((start, turned * share), (start + turned, turned * (1 - share))):
            if away < pi / 2:
                far = max(far, (_reach(text, (sin(side), cos(side))) + 3) / sin(away))
        cost = far + 25 * abs(share - 0.5)
        if cost < least:
            best, least = (far * x, far * y), cost
    return best


class Sketch:
    """Collects what to draw, in any size and with y going up. finish() makes it fit the frame.
    With turned, everything makes a quarter turn first, so a tall and thin shape lies down."""

    def __init__(self, turned: bool = False) -> None:
        self._steps: list[tuple] = []
        self._spots: list[Spot] = []
        self._turned = turned

    def _add(self, kind: str, spots: list[Spot], *more, only: int | None = None) -> None:
        """only says how many of the places are really drawn. The others just show a direction."""
        if self._turned:
            spots = [(-y, x) for x, y in spots]
        self._spots += spots[:only]
        self._steps.append((kind, spots, *more))

    def shape(self, corners: list[Spot]) -> None:
        self._add("shape", corners)

    def fill(self, corners: list[Spot]) -> None:
        """A light grey area without lines around it."""
        self._add("fill", corners)

    def line(self, one: Spot, two: Spot, kind: str = "line") -> None:
        """kind is line, dashed or thin"""
        self._add(kind, [one, two])

    def arrow(self, one: Spot, two: Spot, kind: str = "line") -> None:
        self._add("arrow", [one, two], kind)

    def circle(self, center: Spot, size: float) -> None:
        self._add("circle", [center, (center[0] - size, center[1] - size), (center[0] + size, center[1] + size)])

    def dot(self, spot: Spot) -> None:
        self._add("dot", [spot])

    def angle(self, at: Spot, one: Spot, two: Spot, label: str = "", size: int = 20) -> None:
        """The angle from one to two, going against the clock."""
        self._add("angle", [at, one, two], label, size, only=1)

    def right_angle(self, at: Spot, one: Spot, two: Spot) -> None:
        self._add("right", [at, one, two], only=1)

    def equal(self, one: Spot, two: Spot, marks: int = 1) -> None:
        """Small marks across a side. Sides with the same marks are equally long."""
        self._add("equal", [one, two], marks)

    def parallel(self, one: Spot, two: Spot) -> None:
        """A small arrowhead on a line. Lines with one are parallel."""
        self._add("parallel", [one, two])

    def size(self, one: Spot, two: Spot, label: str, away: Spot, share: float = 0.5) -> None:
        """How long a side is, written next to it, on the side that isn't near the point away.
        share says how far along the side it stands."""
        self._add("size", [one, two, away], label, share, only=2)

    def name(self, spot: Spot, label: str, away: Spot) -> None:
        """A label next to a point, on the side that isn't near the point away."""
        self._add("name", [spot, away], label, only=1)

    def write(self, spot: Spot, label: str) -> None:
        """A label with its middle at this point."""
        self._add("write", [spot], label)

    def finish(self, about: str) -> dict | None:
        """The drawing as the website gets it. about says in a few words what it is, for people who can't see it.
        Nothing comes back when a label would sit on top of something else."""
        xs, ys = [x for x, _ in self._spots], [y for _, y in self._spots]
        scale = min(WIDTH / max(max(xs) - min(xs), 1e-6), TALLEST / max(max(ys) - min(ys), 1e-6))
        while True:
            parts, (left, top, right, bottom) = self._draw(scale)
            if right - left <= WIDTH - 4 and bottom - top <= TALLEST - 4:
                break
            scale *= 0.96
        if _is_crowded(parts):
            return None
        height = round(bottom - top) + 4
        across, down = WIDTH / 2 - (left + right) / 2, 2 - top
        for part in parts:
            places = len(part["at"]) if part["kind"] not in ("circle", "arc") else 2 if part["kind"] == "circle" else 6
            part["at"] = [
                round(value + ((down if index % 2 else across) if index < places else 0), 1) for index, value in enumerate(part["at"])
            ]
        labels = [part["text"] for part in parts if part["kind"] == "label"]
        return {"width": WIDTH, "height": height, "about": f"{about}. Written in it: {', '.join(labels)}." if labels else f"{about}.", "parts": parts}

    def _draw(self, scale: float) -> tuple[list[dict], tuple[float, float, float, float]]:
        """Everything in pixels, with y going down, and the box around it."""
        parts: list[dict] = []
        edges: list[Spot] = []

        def put(kind: str, *spots: Spot, more: tuple = (), text: str = "") -> None:
            parts.append({"kind": kind, "at": [value for spot in spots for value in spot] + list(more), "text": text})
            if kind != "circle":
                edges.extend(spots)

        def write(text: str, x: float, y: float) -> None:
            put("label", (x, y), text=text)
            wide = len(text) * LETTER / 2
            edges.extend([(x - wide, y - TALL / 2), (x + wide, y + TALL / 2)])

        for kind, spots, *more in self._steps:
            spots = [(x * scale, -y * scale) for x, y in spots]
            if kind in ("shape", "fill", "line", "dashed", "thin", "dot"):
                put(kind, *spots)
            elif kind == "arrow":
                one, two = spots
                put(more[0], one, two)
                (x, y), way = two, _unit(two, one)
                for turned in (0.5, -0.5):
                    side = (way[0] * cos(turned) - way[1] * sin(turned), way[0] * sin(turned) + way[1] * cos(turned))
                    put("thin" if more[0] == "thin" else "line", two, (x + 9 * side[0], y + 9 * side[1]))
            elif kind == "circle":
                (x, y), (low, _), _ = spots
                put("circle", (x, y), more=(x - low,))
                edges.extend(spots[1:])
            elif kind == "right":
                at, one, two = spots
                (a, b), (c, d) = _unit(at, one), _unit(at, two)
                put("thin", (at[0] + 11 * a, at[1] + 11 * b), (at[0] + 11 * (a + c), at[1] + 11 * (b + d)))
                put("thin", (at[0] + 11 * (a + c), at[1] + 11 * (b + d)), (at[0] + 11 * c, at[1] + 11 * d))
            elif kind == "equal":
                (x, y), (a, b) = between(*spots), _unit(*spots)
                for number in range(more[0]):
                    along = 5 * (number - (more[0] - 1) / 2)
                    u, v = x + a * along, y + b * along
                    put("line", (u - 5 * b, v + 5 * a), (u + 5 * b, v - 5 * a))
            elif kind == "parallel":
                (x, y), (a, b) = between(*spots, 0.12), _unit(*spots)
                for side in (1, -1):
                    put("line", (x, y), (x - 7 * a - 5 * side * b, y - 7 * b + 5 * side * a))
            elif kind == "size":
                one, two, away = spots
                (x, y), (a, b) = between(one, two, more[1]), _unit(one, two)
                out = (-b, a) if (x - away[0]) * -b + (y - away[1]) * a >= 0 else (b, -a)
                far = _reach(more[0], out) + 5
                write(more[0], x + out[0] * far, y + out[1] * far)
            elif kind == "write":
                write(more[0], *spots[0])
            elif kind == "name":
                spot, away = spots
                out = _unit(away, spot)
                # Until the edge of the label is a little past the point
                far = min(len(more[0]) * LETTER / 2 / max(abs(out[0]), 1e-6), TALL / 2 / max(abs(out[1]), 1e-6)) + 8
                write(more[0], spot[0] + out[0] * far, spot[1] + out[1] * far)
            elif kind == "angle":
                at, one, two = spots
                label, size = more
                start = atan2(at[1] - one[1], one[0] - at[0])
                turned = (atan2(at[1] - two[1], two[0] - at[0]) - start) % (2 * pi)
                spot = lambda far, way: (at[0] + far * cos(way), at[1] - far * sin(way))  # noqa: B023, E731
                put("arc", at, spot(size, start), spot(size, start + turned), more=(size, int(turned > pi)))
                if label:
                    x, y = _spot_in_angle(label, start, turned, size)
                    write(label, at[0] + x, at[1] + y)
        xs, ys = [x for x, _ in edges], [y for _, y in edges]
        return parts, (min(xs) - 3, min(ys) - 3, max(xs) + 3, max(ys) + 3)


def _is_crowded(parts: list[dict]) -> bool:
    """Whether a label touches a line or another label."""
    lines, boxes = [], []
    for part in parts:
        at = part["at"]
        spots = list(zip(at[::2], at[1::2]))
        if part["kind"] == "shape":
            lines += zip(spots, spots[1:] + spots[:1])
        elif part["kind"] in ("line", "dashed", "thin"):
            lines.append(spots)
        elif part["kind"] == "circle":
            around = [on_circle(spots[0], at[2], 6 * step) for step in range(61)]
            lines += zip(around, around[1:])
        elif part["kind"] == "label":
            wide = len(part["text"]) * LETTER / 2
            boxes.append((at[0] - wide, at[1] - TALL / 2 + 2, at[0] + wide, at[1] + TALL / 2 - 2))
    for number, (left, top, right, bottom) in enumerate(boxes):
        if any(left < other[2] and other[0] < right and top < other[3] and other[1] < bottom for other in boxes[number + 1 :]):
            return True
        for one, two in lines:
            # Most lines are nowhere near this label
            if max(one[0], two[0]) <= left or min(one[0], two[0]) >= right or max(one[1], two[1]) <= top or min(one[1], two[1]) >= bottom:
                continue
            steps = int(hypot(two[0] - one[0], two[1] - one[1])) + 1
            if any(left < x < right and top < y < bottom for x, y in (between(one, two, step / steps) for step in range(steps + 1))):
                return True
    return False


def drawn_angle(part: dict) -> float:
    """How many degrees an arc in a finished drawing really is. The tests measure with it."""
    x, y, a, b, c, d, _, large = part["at"]
    turned = degrees(atan2(y - d, c - x) - atan2(y - b, a - x)) % 360
    return turned if (turned > 180) == bool(large) or abs(turned - 180) < 1 else 360 - turned
