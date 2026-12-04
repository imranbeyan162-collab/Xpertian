# api/app/tiers.py
"""The rules of ranked play, written as plain functions so they are easy to test.

People compete in a "track": one field (like Medicine) in one language (like Arabic).
In each track they climb 10 tiers. Groups of up to 20 people at the same tier play one round.
When the round ends, the top quarter moves up, the bottom quarter moves down, and the rest stay."""

import math
from dataclasses import dataclass
from datetime import datetime, timedelta

# The 10 tiers, from the bottom to the top
TIERS = [
    "Circuit",
    "Silicon",
    "Binary",
    "Cyber",
    "Mainframe",
    "Quantum",
    "Nexus",
    "Apex Core",
    "Singularity",
    "Overload",
]
LOWEST_TIER = 1
HIGHEST_TIER = len(TIERS)
# From this tier up, people can join the AI Training Lab
LAB_TIER = 8

GROUP_SIZE = 20
# If a group can't fill up, it still starts after this long, as long as it has this many people
MIN_GROUP = 10
FILL_WAIT = timedelta(hours=24)

TASKS_PER_ROUND = 3
# Each task is judged from 0 to 10. Points = judged score x 10, so one round gives 0 to 300 points.
POINTS_PER_SCORE = 10
MAX_ANSWER_LENGTH = 6000
# Answers that arrive a little after the deadline are still accepted (slow networks)
GRACE = timedelta(seconds=30)
# Someone can compete in up to this many tracks
MAX_TRACKS = 3
# Shown in the consent; when the wording changes, the version changes and people agree again
CONSENT_VERSION = "2026-12"


@dataclass(frozen=True)
class FieldInfo:
    name: str
    # How long the round stays open, and how long each person has once they press Start
    window_hours: int
    answer_minutes: int


# Fields where an AI judge can score answers fairly. Fields that need human judges,
# like religion and traditional knowledge, come later with reviews by top-tier members.
FIELDS: dict[str, FieldInfo] = {
    "software": FieldInfo("Software engineering", 48, 90),
    "medicine": FieldInfo("Medicine", 24, 60),
    "law": FieldInfo("Law", 24, 60),
    "math": FieldInfo("Mathematics", 24, 60),
    "science": FieldInfo("Science", 24, 60),
    "business": FieldInfo("Business and finance", 24, 60),
    "language": FieldInfo("Language and writing", 24, 60),
    "history": FieldInfo("History and culture", 24, 60),
    "football": FieldInfo("Football", 24, 60),
}

# Languages people can compete in. Each challenge is written and judged in its language.
LANGUAGES: dict[str, str] = {
    "en": "English",
    "ar": "Arabic",
    "zh": "Chinese",
    "es": "Spanish",
    "fr": "French",
    "pt": "Portuguese",
    "ru": "Russian",
    "hi": "Hindi",
    "bn": "Bengali",
    "ur": "Urdu",
    "id": "Indonesian",
    "tr": "Turkish",
    "fa": "Persian",
    "de": "German",
    "it": "Italian",
    "ja": "Japanese",
    "ko": "Korean",
    "vi": "Vietnamese",
    "th": "Thai",
    "sw": "Swahili",
    "am": "Amharic",
    "om": "Afaan Oromo",
    "ti": "Tigrinya",
    "so": "Somali",
    "ha": "Hausa",
    "yo": "Yoruba",
    "ig": "Igbo",
    "zu": "Zulu",
}

# Each language's own name for itself, shown next to the English name so people find their language fast
NATIVE_NAMES: dict[str, str] = {
    "ar": "العربية",
    "zh": "中文",
    "es": "Español",
    "fr": "Français",
    "pt": "Português",
    "ru": "Русский",
    "hi": "हिन्दी",
    "bn": "বাংলা",
    "ur": "اردو",
    "id": "Bahasa Indonesia",
    "tr": "Türkçe",
    "fa": "فارسی",
    "de": "Deutsch",
    "it": "Italiano",
    "ja": "日本語",
    "ko": "한국어",
    "vi": "Tiếng Việt",
    "th": "ไทย",
    "sw": "Kiswahili",
    "am": "አማርኛ",
    "om": "Afaan Oromoo",
    "ti": "ትግርኛ",
    "so": "Soomaali",
    "yo": "Yorùbá",
    "zu": "isiZulu",
}


def tier_name(tier: int) -> str:
    return TIERS[clamp_tier(tier) - 1]


def clamp_tier(tier: int) -> int:
    return max(LOWEST_TIER, min(HIGHEST_TIER, tier))


def ready_to_form(waiting: int, oldest_joined_at: datetime | None, now: datetime) -> bool:
    """Is there a group to start? Yes with 20 people, or with 10+ who have waited a day."""
    if waiting >= GROUP_SIZE:
        return True
    if waiting >= MIN_GROUP and oldest_joined_at is not None:
        return now - oldest_joined_at >= FILL_WAIT
    return False


@dataclass(frozen=True)
class Entry:
    """One person in a finished round, as the referee sees them."""

    key: object
    submitted: bool
    points: int
    submitted_at: datetime | None
    # Breaks the last ties so the order never changes from one look to the next
    order: int


@dataclass(frozen=True)
class Outcome:
    key: object
    place: int
    move: str  # "up", "stay" or "down"
    tier_after: int


def rank(entries: list[Entry]) -> list[Entry]:
    """Highest points first. Equal points: whoever sent their answers first.
    People who never sent answers come last."""

    def sort_key(entry: Entry):
        sent = entry.submitted_at.timestamp() if entry.submitted_at else math.inf
        if not entry.submitted:
            return (1, 0, math.inf, entry.order)
        return (0, -entry.points, sent, entry.order)

    return sorted(entries, key=sort_key)


def moves_per_side(group_size: int) -> int:
    """How many move up, and how many move down: a quarter of the group, rounded down.
    20 people -> 5 up and 5 down. 12 people -> 3 and 3."""
    return group_size // 4


def plan_moves(entries: list[Entry], tier: int) -> list[Outcome]:
    """Who moves up, who stays and who moves down after a round.

    - Places 1 to 5 (in a group of 20) move up, if they sent answers and scored above zero.
    - The last 5 places move down. Nobody drops below the first tier.
    - Nobody moves above the top tier.
    - Everyone else stays."""
    ordered = rank(entries)
    size = len(ordered)
    quarter = moves_per_side(size)
    up_places = quarter if tier < HIGHEST_TIER else 0
    down_places = quarter if tier > LOWEST_TIER else 0

    outcomes = []
    for index, entry in enumerate(ordered):
        place = index + 1
        if place <= up_places and entry.submitted and entry.points > 0:
            move = "up"
        elif place > size - down_places:
            move = "down"
        else:
            move = "stay"
        change = {"up": 1, "stay": 0, "down": -1}[move]
        outcomes.append(Outcome(entry.key, place, move, clamp_tier(tier + change)))
    return outcomes


def personal_deadline(started_at: datetime, answer_minutes: int, round_ends_at: datetime) -> datetime:
    """Your own time limit: your minutes from the moment you press Start, but never past the end of the round."""
    return min(started_at + timedelta(minutes=answer_minutes), round_ends_at)


def seconds_until(moment: datetime, now: datetime) -> int:
    return max(0, math.ceil((moment - now).total_seconds()))


def points_for(scores: list[int]) -> int:
    """Judged scores (0 to 10 each) -> points."""
    return sum(max(0, min(10, score)) for score in scores) * POINTS_PER_SCORE
