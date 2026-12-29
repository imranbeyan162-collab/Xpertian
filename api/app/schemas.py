# api/app/schemas.py
import uuid
from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, StringConstraints, field_validator

from app.fields import OPEN_FIELDS, TOPICS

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
    # The end of a friend's invite link. Needed while Xpertia isn't open to everyone.
    invite: str = Field(default="", max_length=20)


class DoorOut(BaseModel):
    """Whether new people need an invite link right now."""

    link_needed: bool


class InviteLinkOut(BaseModel):
    """Your own invite link: its code, and how many people joined with it."""

    code: str
    joined: int


class InviterOut(BaseModel):
    """Who an invite link belongs to."""

    username: str
    name: str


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


class Finish(BaseModel):
    """Where someone finished in one challenge, like 2nd of 5."""

    place: int
    players: int


class TopicRecord(BaseModel):
    """How someone does in one topic, as other people see it."""

    key: str
    name: str
    points: int
    level: int
    # How many opponents they finished ahead of, out of everyone they met
    beaten: int
    met: int
    # Their places in the latest challenges, newest first
    latest: list[Finish]


class Versus(BaseModel):
    """You against one other person. Ties are the matches that are left over."""

    matches: int
    won: int
    lost: int


class RecordOut(BaseModel):
    """The topics someone plays for points, best first, and how you stand against them."""

    topics: list[TopicRecord]
    # Empty when you look at yourself
    versus: Versus | None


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
    """What a person sends to play with our own questions. They're picked when the host presses Start,
    at the level of the players' points. Nobody picks a level."""

    topic: str = Field(max_length=30)
    question_count: int = Field(ge=3, le=20)

    @field_validator("topic")
    @classmethod
    def open_topic(cls, topic: str) -> str:
        if topic not in TOPICS:
            raise ValueError("That topic isn't open yet.")
        return topic


class ChallengeGenerate(BaseModel):
    """What a person sends to have the AI build a challenge."""

    topic: TopicText
    question_count: int = Field(ge=3, le=20)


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
    # Where the questions come from: "bank" or "topic". Older ones can say "photo".
    source: str = "topic"
    # The topic it counts for, like "geometry", or empty for one about the host's own topic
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
    """One player in the room, and how many questions they have behind them."""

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
    # The most time one player can take for all the questions together
    duration_seconds: int
    # About how long each question gets
    seconds_each: int
    question_count: int
    host: str
    host_name: str
    is_host: bool
    # The username of the person asking
    you: str
    players: list[PlayerOut]
    # The most time it can still take until everyone is through. Only set once the challenge has started.
    seconds_left: int | None
    # The host's connections, so they can invite them. Empty for everyone else.
    invitable: list[InvitableOut]
    # The topic it counts for, in words, like "Geometry". Empty when there is none.
    topic_name: str
    # Whether it gives points: before the start, if it started now; after the start, for good
    points_on: bool
    # Why it's just for fun, when it is
    points_note: str
    # What each place wins or loses for you, with the players in the room now. Empty when it's just for fun.
    points_by_place: list[int]
    # The level of the questions, 1 to 10. 0 when they aren't from our bank.
    level: int = 0


class VoicePass(BaseModel):
    """What the browser needs to join a voice room."""

    url: str
    token: str


class AnswerIn(BaseModel):
    """A player's answer to the question in front of them: the option they picked, or the number they typed.
    Or a pass, when they don't know it or their time ran out."""

    question_id: uuid.UUID
    chosen_index: int | None = Field(default=None, ge=0, le=9)
    typed: str | None = Field(default=None, max_length=40)
    passed: bool = False


class ReportIn(BaseModel):
    """A player says something is wrong with a question."""

    question_id: uuid.UUID
    reason: Literal["wrong_answer", "unclear", "other"]


class DrawingPart(BaseModel):
    """One line, arc or label of a drawing."""

    kind: str
    at: list[float]
    text: str = ""


class Drawing(BaseModel):
    """A drawing that goes with a question. It's never exact, so nobody can measure the answer."""

    width: float
    height: float
    # What it shows, for people who can't see it
    about: str
    parts: list[DrawingPart]


class GameQuestion(BaseModel):
    """A question as a player sees it."""

    id: uuid.UUID
    text: str
    # Empty for questions without a drawing
    drawing: Drawing | None = None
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
    """The game as one player sees it. While it runs, that's only the one question in front of them."""

    status: str
    question_count: int = 0
    # The question in front of you. Empty in the pause before it opens, once you're through, and after the end.
    current: GameQuestion | None = None
    # Its number, from 1. In the pause it's the number of the question that comes next, and 0 once you're through.
    number: int = 0
    # In the pause: the seconds until that question opens
    opens_in: float = 0
    # The clock of that question: how long it gets, and how much of that is left
    question_seconds: int = 0
    question_seconds_left: float = 0
    # The most time until everyone is through
    seconds_left: int = 0
    # All the questions with their answers. Empty until the challenge is finished.
    questions: list[GameQuestion] = []
    # Empty until the challenge is finished
    ranking: list[RankRow] = []
    topic_name: str = ""
    points_on: bool = False
    points_note: str = ""
    # Your points in this topic after the challenge. Only set once points were given.
    your_total: int | None = None


# ---------- Points ----------


class FieldOut(BaseModel):
    """A field people can play in."""

    key: str
    name: str


class MyTopicPoints(BaseModel):
    """Your points in one topic, and the level that comes with them."""

    key: str
    name: str
    points: int
    level: int
    played: int
    won: int
    # The topic these points come from when you haven't played this one yet, like "Geometry". Empty otherwise.
    start_from: str = ""
    # How many point challenges you have left today. None when there's no daily total for you here.
    left_today: int | None = None


class MyPointsOut(BaseModel):
    """Your points in every topic. They're never added together."""

    # Your field now, like "medicine", or "other". Empty until you pick one.
    field: str
    # The topics of your field. Where you haven't played yet, it says where you'd start. Empty when your field isn't open.
    topics: list[MyTopicPoints]
    # Points you kept from other fields you played before, most first
    others: list[MyTopicPoints]
