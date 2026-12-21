# api/app/schemas.py
import uuid
from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, StringConstraints, field_validator

from app.fields import OPEN_FIELDS

# ---------- Fields ----------


class FieldChoice(BaseModel):
    """Picking your field: one of the open fields in fields.py."""

    field: str = Field(min_length=2, max_length=30, pattern=r"^[a-z]+$")

    @field_validator("field")
    @classmethod
    def open_field(cls, field: str) -> str:
        if field not in OPEN_FIELDS:
            raise ValueError("That field isn't open yet.")
        return field


# ---------- Accounts ----------


class UserCreate(FieldChoice):
    """What a person must send us to sign up. Anything else is rejected."""

    email: EmailStr
    username: str = Field(min_length=3, max_length=30, pattern=r"^[a-zA-Z0-9_]+$")
    password: str = Field(min_length=8, max_length=128)


class UserLogin(BaseModel):
    """What a person must send us to log in."""

    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class UserOut(BaseModel):
    """What we send back. Notice: no password in here, ever."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: EmailStr
    username: str
    display_name: str
    # Where to load the profile photo from, or empty if there is none
    avatar_url: str | None = None
    # Your field, like "medicine", or "other". Empty until you pick one.
    field: str = ""
    field_other: str = ""
    created_at: datetime


# ---------- Profiles and connections ----------

NameText = Annotated[str, StringConstraints(strip_whitespace=True, max_length=60)]
HeadlineText = Annotated[str, StringConstraints(strip_whitespace=True, max_length=120)]
BioText = Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)]
InterestText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=30)]


class ProfileUpdate(BaseModel):
    """What a person sends to change their own profile."""

    display_name: NameText
    headline: HeadlineText
    bio: BioText
    interests: list[InterestText] = Field(max_length=10)

    @field_validator("interests")
    @classmethod
    def no_repeats(cls, interests: list[str]) -> list[str]:
        """Drop interests that are written twice, like "Maths" and "maths"."""
        seen: set[str] = set()
        unique = []
        for interest in interests:
            if interest.lower() not in seen:
                seen.add(interest.lower())
                unique.append(interest)
        return unique


# A profile photo: a small JPEG picture written as base64 text.
# 400,000 characters is about 300 KB, far more than a 256 x 256 photo needs.
AvatarText = Annotated[str, StringConstraints(min_length=100, max_length=400_000)]


class AvatarIn(BaseModel):
    """A new profile photo."""

    photo: AvatarText


class ProfileOut(BaseModel):
    """A profile as other people see it. Notice: no email in here."""

    username: str
    display_name: str
    # Where to load the profile photo from, or empty if there is none
    avatar_url: str | None
    headline: str
    bio: str
    interests: list[str]
    # Their field, like "medicine", and its name, like "Medicine and health"
    field: str
    field_name: str
    # How this person relates to whoever is asking:
    # "self", "none", "connected", "request_sent" or "request_received"
    relation: str
    # True when they are using the app right now. Only your connections can see this.
    online: bool
    # Interests this person has in common with whoever is asking
    shared_interests: list[str]


class ConnectionsOut(BaseModel):
    """Everyone you're connected to, plus requests waiting in both directions."""

    connected: list[ProfileOut]
    received: list[ProfileOut]
    sent: list[ProfileOut]


# ---------- Challenges ----------

# Text with the spaces at both ends removed, and a size limit
# At least 2 characters, so short topics work, like "AI"
TopicText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=200)]


class ChallengeFromBank(BaseModel):
    """What a person sends to play with our own questions. They're picked when the host presses Start."""

    question_count: int = Field(ge=3, le=20)
    duration_seconds: int = Field(ge=30, le=3600)
    # 1 to 10, or 0 for the players' own level
    level: int = Field(default=0, ge=0, le=10)


class ChallengeGenerate(BaseModel):
    """What a person sends to have the AI build a challenge."""

    topic: TopicText
    question_count: int = Field(ge=3, le=20)
    difficulty: Literal["easy", "medium", "hard"]
    duration_seconds: int = Field(ge=30, le=3600)


# One photo: JPEG bytes written as base64 text. About 4 million characters is 3 MB.
PhotoText = Annotated[str, StringConstraints(min_length=100, max_length=4_200_000)]


class ChallengeFromPhotos(BaseModel):
    """What a person sends to have the AI build a challenge from photos of a paper."""

    photos: list[PhotoText] = Field(min_length=1, max_length=3)
    duration_seconds: int = Field(ge=30, le=3600)


class ChallengeSummary(BaseModel):
    """What we send back about a challenge.
    No questions and no answers in here, so nobody can peek before playing."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str
    duration_seconds: int
    join_code: str
    status: str
    # "waiting" before the start, "live" while it runs, "finished" after
    phase: str
    question_count: int
    # Where the questions come from: "bank", "topic" or "photo"
    source: str = "topic"
    # The field it counts for, or empty for a challenge made from a photo
    field: str = ""
    created_at: datetime


# ---------- Playing ----------


class JoinRequest(BaseModel):
    """What a person sends to enter a room: its 6-character code.
    The code only works for the host and for people who were invited."""

    code: str = Field(min_length=6, max_length=6, pattern=r"^[A-Za-z0-9]+$")


class InviteRequest(BaseModel):
    """Who the host wants to invite."""

    username: str = Field(min_length=3, max_length=30, pattern=r"^[a-zA-Z0-9_]+$")


class InvitableOut(BaseModel):
    """One of the host's connections, and where their invitation stands."""

    username: str
    display_name: str
    avatar_url: str | None
    # "none" = not invited yet, "invited", "joined" or "declined"
    state: str
    # True when they are using the app right now
    online: bool


class InvitationOut(BaseModel):
    """An invitation waiting for your answer."""

    id: uuid.UUID
    title: str
    host: str
    host_name: str
    host_avatar_url: str | None
    question_count: int
    duration_seconds: int


class InvitationAccepted(BaseModel):
    """Where to go after accepting: the room's code."""

    join_code: str


class PlayerOut(BaseModel):
    """One player in the room, and how many questions they have answered."""

    username: str
    display_name: str
    avatar_url: str | None
    answered: int


class LobbyOut(BaseModel):
    """Everything the waiting room needs to show. No questions, no answers."""

    title: str
    join_code: str
    # "draft" = waiting in the lobby, "live" = being played, "finished" = it's over
    status: str
    duration_seconds: int
    question_count: int
    host: str
    host_name: str
    is_host: bool
    # The username of the person asking
    you: str
    players: list[PlayerOut]
    # Only set once the challenge has started
    seconds_left: int | None
    # The host's connections, so they can invite them. Empty for everyone else.
    invitable: list[InvitableOut]
    # The field it counts for, in words, like "Medicine". Empty when there is none.
    field_name: str
    # Whether it gives points: before the start, if it started now; after the start, for good
    points_on: bool
    # Why it's just for fun, when it is
    points_note: str
    # What each place wins or loses with the players in the room now. Empty when it's just for fun.
    points_by_place: list[int]
    # The level of the questions, 1 to 10. 0 when they aren't from our bank.
    level: int = 0


class VoicePass(BaseModel):
    """What the browser needs to join a voice room."""

    url: str
    token: str


class AnswerIn(BaseModel):
    """A player's answer to one question: the option they picked, or the number they typed."""

    question_id: uuid.UUID
    chosen_index: int | None = Field(default=None, ge=0, le=9)
    typed: str | None = Field(default=None, max_length=40)


class ReportIn(BaseModel):
    """A player says something is wrong with a question."""

    question_id: uuid.UUID
    reason: Literal["wrong_answer", "unclear", "other"]


class GameQuestion(BaseModel):
    """A question as a player sees it."""

    id: uuid.UUID
    text: str
    # The options to pick from. Empty when the answer is a number you type.
    options: list[str]
    # What this player picked or typed, or empty if they haven't answered yet
    your_answer: int | None
    your_typed: str | None
    # The right answer, and whether this player got it. These stay empty until the challenge is finished.
    correct_index: int | None
    correct_answer: str | None
    got_it: bool | None
    # Whether this player already reported it
    reported: bool = False


class RankRow(BaseModel):
    """One line of the final ranking."""

    username: str
    display_name: str
    avatar_url: str | None
    score: int
    correct: int
    answered: int
    # How this challenge changed their points. Empty when it was just for fun.
    points_change: int | None = None


class GameOut(BaseModel):
    """The game as one player sees it."""

    status: str
    seconds_left: int
    questions: list[GameQuestion]
    # Empty until the challenge is finished
    ranking: list[RankRow]
    field_name: str = ""
    points_on: bool = False
    points_note: str = ""
    # Your points in this field after the challenge. Only set once points were given.
    your_total: int | None = None


# ---------- Points ----------


class FieldOut(BaseModel):
    """A field people can play in."""

    key: str
    name: str


class MyFieldPoints(BaseModel):
    """Your points in one field."""

    key: str
    name: str
    points: int
    played: int
    won: int


class MyPointsOut(BaseModel):
    """Your points: in your field now, and in fields you played before. They're never added together."""

    # Your field now, like "medicine", or "other". Empty until you pick one.
    field: str
    # Your points in it, 0 if you haven't played yet. None when your field doesn't give points.
    current: MyFieldPoints | None
    # Points you kept in other fields you played before, most first
    others: list[MyFieldPoints]
