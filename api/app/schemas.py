import uuid
from datetime import datetime
from typing import Annotated

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    StringConstraints,
    model_validator,
)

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
TitleText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=120)]
QuestionText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]
OptionText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]


class QuestionCreate(BaseModel):
    """One question, as the creator sends it."""

    text: QuestionText
    options: list[OptionText] = Field(min_length=2, max_length=6)
    correct_index: int = Field(ge=0)

    @model_validator(mode="after")
    def check_options(self):
        if self.correct_index >= len(self.options):
            raise ValueError("The correct answer must be one of the options.")
        if len({option.lower() for option in self.options}) != len(self.options):
            raise ValueError("Each option must be different.")
        return self


class ChallengeCreate(BaseModel):
    """A whole challenge, as the creator sends it."""

    title: TitleText
    duration_seconds: int = Field(ge=30, le=3600)
    questions: list[QuestionCreate] = Field(min_length=1, max_length=50)


class QuestionOwnerOut(BaseModel):
    """A question as its creator sees it, with the right answer.
    Players must never receive this one."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    position: int
    text: str
    options: list[str]
    correct_index: int


class ChallengeSummary(BaseModel):
    """The short version, for lists."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str
    duration_seconds: int
    join_code: str
    status: str
    question_count: int
    created_at: datetime


class ChallengeOut(ChallengeSummary):
    """The full version, for the creator."""

    questions: list[QuestionOwnerOut]