# api/app/ranked_schemas.py
"""What goes in and out of the ranked routes."""

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from app.tiers import FIELDS, LANGUAGES, MAX_ANSWER_LENGTH, TASKS_PER_ROUND


class TierOut(BaseModel):
    number: int
    name: str
    # True for the tiers that open the AI Training Lab
    lab: bool


class FieldOut(BaseModel):
    key: str
    name: str
    window_hours: int
    answer_minutes: int


class LanguageOut(BaseModel):
    code: str
    name: str
    # The language's own name for itself, or None when it's the same as the English name
    native: str | None = None


class RankedOptions(BaseModel):
    tiers: list[TierOut]
    fields: list[FieldOut]
    languages: list[LanguageOut]
    group_size: int
    min_group: int
    max_tracks: int


class LastResult(BaseModel):
    round_id: uuid.UUID
    place: int
    group_size: int
    move: str
    tier_before: int
    tier_after: int
    points: int


class TrackOut(BaseModel):
    field: str
    language: str
    tier: int
    best_tier: int
    points: int
    rounds_played: int
    # idle: not waiting or playing. waiting: in line for a group. preparing: the AI is writing the tasks.
    # playing: the round is open. done: you sent your answers and the round hasn't closed yet.
    state: Literal["idle", "waiting", "preparing", "playing", "done"]
    waiting_count: int | None = None
    round_id: uuid.UUID | None = None
    round_title: str | None = None
    seconds_left: int | None = None
    last_result: LastResult | None = None


class RankedMe(BaseModel):
    consented: bool
    tracks: list[TrackOut]
    max_tracks: int


class ConsentIn(BaseModel):
    adult: bool
    agree: bool


class TrackIn(BaseModel):
    field: str
    language: str

    @field_validator("field")
    @classmethod
    def known_field(cls, value: str) -> str:
        if value not in FIELDS:
            raise ValueError("Pick a field from the list.")
        return value

    @field_validator("language")
    @classmethod
    def known_language(cls, value: str) -> str:
        if value not in LANGUAGES:
            raise ValueError("Pick a language from the list.")
        return value


class RoundTaskOut(BaseModel):
    id: uuid.UUID
    position: int
    prompt: str
    my_answer: str | None = None
    score: int | None = None
    feedback: str | None = None


class RoundMemberOut(BaseModel):
    username: str
    display_name: str
    avatar_url: str | None
    you: bool
    # Shown to everyone: "joined", "started", "submitted" or "scored"
    status: str
    # Only filled in once the round is closed
    place: int | None = None
    points: int | None = None
    move: str | None = None


class RoundOut(BaseModel):
    id: uuid.UUID
    title: str
    field: str
    language: str
    tier: int
    tier_name: str
    status: Literal["preparing", "open", "closed"]
    group_size: int
    answer_minutes: int
    # How many tasks there are, even before you can see them
    task_count: int
    # Until the whole round closes
    seconds_left: int | None
    my_status: str
    # Your own time left after pressing Start
    my_seconds_left: int | None
    my_points: int | None
    submitted_count: int
    tasks: list[RoundTaskOut]
    members: list[RoundMemberOut]
    # Filled in once the round is closed
    my_place: int | None = None
    my_move: str | None = None
    tier_after: int | None = None


class AnswerText(BaseModel):
    task_id: uuid.UUID
    text: str = Field(default="", max_length=MAX_ANSWER_LENGTH)


class SubmitIn(BaseModel):
    answers: list[AnswerText] = Field(max_length=TASKS_PER_ROUND)
    paste_attempts: int = Field(default=0, ge=0, le=10_000)


class DraftSaved(BaseModel):
    saved_at: datetime
