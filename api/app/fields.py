# api/app/fields.py
"""The fields people work in. Each person picks one, and points are counted separately in each."""

# The fields that give points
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

# People whose field isn't listed pick this. They play just for fun until we add their field.
OTHER = "other"

# Everything a person can pick as their field
FIELD_CHOICES = [*FIELDS, OTHER]


def field_name(key: str) -> str:
    """The name people read, like "Medicine and health". Empty for "other", a missing or an unknown field."""
    return FIELDS.get(key, "")
