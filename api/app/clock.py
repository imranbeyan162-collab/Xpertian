# api/app/clock.py
"""The referee's clock. One place decides whether a challenge is waiting, live or finished, which question
each player is on, and how long a question may take.

Every question has its own clock, and it runs for each player on their own: the next question opens the moment
they answer or their time runs out. All of it is worked out here from the start time and the saved answers,
so nobody can stop their clock, stretch it, or see a question early."""

import math
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

# Thinking time in seconds for levels 1 to 10
THINKING = (25, 35, 45, 55, 65, 80, 100, 120, 150, 180)
# Thinking time when you only pick an option
CHOOSING = {"easy": 15, "medium": 25, "hard": 40}
# How many letters people read in a second, so a long question gets more time
READING = 18
# Most questions are about this long
USUAL_LENGTH = 150
# An answer may arrive this much later than the clock on the screen, because the internet takes a moment
GRACE_SECONDS = 2


# ---------- How long a question may take ----------


def _in_steps_of_five(seconds: float) -> int:
    return 5 * math.ceil(seconds / 5)


def seconds_for(difficulty: float, text: str) -> int:
    """The time for one question where you work out the answer. Harder and longer questions get more."""
    place = max(1.0, min(float(len(THINKING)), difficulty)) - 1
    below = int(place)
    above = min(below + 1, len(THINKING) - 1)
    thinking = THINKING[below] + (place - below) * (THINKING[above] - THINKING[below])
    return _in_steps_of_five(thinking + len(text) / READING)


def usual_seconds(level: int) -> int:
    """About how long a question at this level gets, before we know which question it is."""
    return seconds_for(level, "x" * USUAL_LENGTH)


def seconds_to_choose(difficulty: str, text: str, options: list[str]) -> int:
    """The time for a question where you pick one of the options."""
    return _in_steps_of_five(CHOOSING[difficulty] + len(text + "".join(options)) / READING)


# ---------- Who is on which question ----------


@dataclass(frozen=True)
class Turn:
    """Where one player is."""

    # The question in front of them: 0 is the first. As many as there are questions means they're done.
    index: int
    # When that question opened, or when they finished
    opened_at: datetime


def has_own_clocks(challenge) -> bool:
    """False for challenges from before December 2026, which had one clock for all their questions."""
    return all(question.seconds > 0 for question in challenge.questions)


def last_moment(challenge) -> datetime:
    """When the clock stops for everyone, even for someone who never answers."""
    if not has_own_clocks(challenge):
        return challenge.started_at + timedelta(seconds=challenge.duration_seconds)
    return challenge.started_at + timedelta(seconds=sum(q.seconds + GRACE_SECONDS for q in challenge.questions))


def turn_of(challenge, participant, now: datetime) -> Turn:
    """Which question this player is on. Only for challenges where every question has its own clock."""
    answered = {answer.question_id: answer.answered_at for answer in participant.answers}
    opened = challenge.started_at
    for index, question in enumerate(challenge.questions):
        closes = opened + timedelta(seconds=question.seconds + GRACE_SECONDS)
        moves_on = answered.get(question.id, closes)
        if moves_on > now:
            return Turn(index, opened)
        opened = moves_on
    return Turn(len(challenge.questions), opened)


def time_left(challenge, turn: Turn, now: datetime) -> float:
    """Seconds left on the question in front of a player, as their screen shows it."""
    if turn.index >= len(challenge.questions):
        return 0.0
    used = (now - turn.opened_at).total_seconds()
    return max(0.0, challenge.questions[turn.index].seconds - used)


def finished_at(challenge, participant) -> datetime:
    """When this player was through all the questions. It decides who wins when two have as many right."""
    end = last_moment(challenge)
    if not has_own_clocks(challenge):
        return max((answer.answered_at for answer in participant.answers), default=end)
    return turn_of(challenge, participant, end).opened_at


def progress(challenge, participant, now: datetime) -> int:
    """How many questions this player has behind them."""
    if challenge.started_at is None:
        return 0
    if not has_own_clocks(challenge):
        return len(participant.answers)
    return turn_of(challenge, participant, now).index


# ---------- The whole challenge ----------


def clock(challenge) -> tuple[str, int | None]:
    """The real status, and the most seconds it can still take. The server is the only referee.

    Returns ("draft", None) before the start, ("live", seconds) while anyone is still playing,
    and ("finished", 0) once time is up or everyone is through all the questions."""
    if challenge.status != "live" or challenge.started_at is None:
        return challenge.status, None

    now = datetime.now(timezone.utc)
    total = len(challenge.questions)
    players = challenge.participants
    left = (last_moment(challenge) - now).total_seconds()
    if total > 0 and players and has_own_clocks(challenge):
        # The slowest player decides: the rest of their question, plus all the ones after it
        left = 0.0
        for participant in players:
            turn = turn_of(challenge, participant, now)
            rest = sum(question.seconds + GRACE_SECONDS for question in challenge.questions[turn.index :])
            if rest:
                left = max(left, rest - (now - turn.opened_at).total_seconds())
    elif total > 0 and players and all(len(participant.answers) >= total for participant in players):
        left = 0.0
    if left <= 0:
        return "finished", 0
    return "live", math.ceil(left)


def phase_of(challenge) -> str:
    """The same answer in plain words for lists: "waiting", "live" or "finished"."""
    current_status, _ = clock(challenge)
    return "waiting" if current_status == "draft" else current_status
