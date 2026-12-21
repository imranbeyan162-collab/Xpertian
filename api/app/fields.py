# api/app/fields.py
"""The fields people work in. Points are counted separately in each."""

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

# The fields people can join and win points in right now. We start with mathematics,
# then open programming, then physics. The website has the same list in web/lib/fields.ts.
OPEN_FIELDS = ["math"]

# Older accounts could pick this when their field wasn't listed
OTHER = "other"


def field_name(key: str) -> str:
    """The name people read, like "Medicine and health". Empty for "other", a missing or an unknown field."""
    return FIELDS.get(key, "")
