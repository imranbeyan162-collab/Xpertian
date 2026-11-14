# api/app/schemas.py
import uuid
from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, StringConstraints

# ---------- Accounts ----------


class UserCreate(BaseModel):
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
    created_at: datetime


# ---------- Challenges ----------

# Text with the spaces at both ends removed, and a size limit
TopicText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=200)]


class ChallengeGenerate(BaseModel):
    """What a person sends to have the AI build a challenge."""

    topic: TopicText
    question_count: int = Field(ge=3, le=20)
    difficulty: Literal["easy", "medium", "hard"]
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
    question_count: int
    created_at: datetime


# ---------- Playing ----------


class JoinRequest(BaseModel):
    """What a person sends to join a challenge: its 6-character code."""

    code: str = Field(min_length=6, max_length=6, pattern=r"^[A-Za-z0-9]+$")


class LobbyOut(BaseModel):
    """Everything the waiting room needs to show. No questions, no answers."""

    title: str
    join_code: str
    # "draft" = waiting in the lobby, "live" = being played, "finished" = time is up
    status: str
    duration_seconds: int
    question_count: int
    host: str
    is_host: bool
    players: list[str]
    # Only set while the challenge is live
    seconds_left: int | None