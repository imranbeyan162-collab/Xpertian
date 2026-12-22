# api/app/fields.py
"""The fields people work in, and the topics they compete in. Points are counted separately in each topic."""

from dataclasses import dataclass

# Every field we know by name. Older accounts may still have one that isn't open.
FIELDS: dict[str, str] = {
    "software": "Software engineering",
    "data": "Data and AI",
    "medicine": "Medicine and health",
    "law": "Law",
    "business": "Business and finance",
    "engineering": "Engineering",
    "math": "Mathematics",
    "science": "Science",
    "teaching": "Teaching",
    "language": "Language and writing",
    "design": "Design",
}

# The fields people can join and win points in right now. We start with mathematics.
# The website has the same list in web/lib/fields.ts.
OPEN_FIELDS = ["math"]


@dataclass(frozen=True)
class Topic:
    """Something you compete in. Every topic has its own points and its own level."""

    name: str
    field: str
    # Which kinds of questions it has, or empty for all of them
    area: str = ""


# The topics people can play right now. The key is what challenges and points are saved under, so "math"
# keeps everything from before geometry had its own topic. The website has the same list in web/lib/fields.ts.
TOPICS: dict[str, Topic] = {
    "geometry": Topic("Geometry", "math", "Geometry"),
    "math": Topic("Mixed maths", "math"),
}

# Older accounts could pick this when their field wasn't listed
OTHER = "other"


def field_name(key: str) -> str:
    """The name people read, like "Medicine and health". Empty for "other", a missing or an unknown field."""
    return FIELDS.get(key, "")


def topic_name(key: str) -> str:
    """The name of a topic, like "Geometry". Points from before we had topics are named after their field."""
    return TOPICS[key].name if key in TOPICS else field_name(key)
