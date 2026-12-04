# api/app/ranked_models.py
"""The tables for ranked play. They are new tables; the tables for casual challenges are not touched.

Everything people write in ranked play is kept here in a tidy shape: the task, the answer,
the score, the judge's feedback, the timing, the field, the language and the tier.
Only people who said yes in the consent take part, so their answers can be used to train AI."""

import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, String, Text, UniqueConstraint, func, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models import User


class RankedConsent(Base):
    """One row = one person said yes to the ranked rules (18 or older, answers can train AI)."""

    __tablename__ = "ranked_consents"
    __table_args__ = (UniqueConstraint("user_id", "version"),)

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    # Which wording they agreed to
    version: Mapped[str] = mapped_column(String(20))
    is_adult: Mapped[bool]
    accepted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class RankedStanding(Base):
    """One row = one person's place in one track (a field in a language)."""

    __tablename__ = "ranked_standings"
    __table_args__ = (UniqueConstraint("user_id", "field", "language"),)

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    field: Mapped[str] = mapped_column(String(30))
    language: Mapped[str] = mapped_column(String(10))
    tier: Mapped[int] = mapped_column(default=1, server_default=text("1"))
    best_tier: Mapped[int] = mapped_column(default=1, server_default=text("1"))
    # All points earned in this track. Later used for pay in the AI Training Lab.
    points_total: Mapped[int] = mapped_column(default=0, server_default=text("0"))
    rounds_played: Mapped[int] = mapped_column(default=0, server_default=text("0"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class RankedQueueEntry(Base):
    """One row = one person waiting for a group in one track at one tier."""

    __tablename__ = "ranked_queue"
    __table_args__ = (
        # One place in line per track
        UniqueConstraint("user_id", "field", "language"),
        Index("ix_ranked_queue_line", "field", "language", "tier", "joined_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    field: Mapped[str] = mapped_column(String(30))
    language: Mapped[str] = mapped_column(String(10))
    tier: Mapped[int]
    joined_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class RankedRound(Base):
    """One row = one group of up to 20 people playing one round with the same tasks."""

    __tablename__ = "ranked_rounds"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    field: Mapped[str] = mapped_column(String(30))
    language: Mapped[str] = mapped_column(String(10))
    tier: Mapped[int]
    title: Mapped[str] = mapped_column(String(120), default="")
    # "preparing" while the AI writes the tasks, "open" while people answer, "closed" when it's over
    status: Mapped[str] = mapped_column(String(20), default="preparing", index=True)
    group_size: Mapped[int]
    window_hours: Mapped[int]
    answer_minutes: Mapped[int]
    starts_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    ends_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, index=True)
    # Set while one request is asking the AI for the tasks, so two requests don't both do it
    claimed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    # Practice rounds (made by the practice script) are kept apart from real data
    is_practice: Mapped[bool] = mapped_column(default=False, server_default=text("false"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    tasks: Mapped[list["RankedTask"]] = relationship(
        back_populates="round", cascade="all, delete-orphan", order_by="RankedTask.position"
    )
    members: Mapped[list["RankedMember"]] = relationship(
        back_populates="round", cascade="all, delete-orphan", order_by="RankedMember.created_at"
    )


class RankedTask(Base):
    """One row = one task in a round. The scoring guide is only for the AI judge, never for players."""

    __tablename__ = "ranked_tasks"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    round_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("ranked_rounds.id", ondelete="CASCADE"), index=True)
    position: Mapped[int]
    prompt: Mapped[str] = mapped_column(Text)
    rubric: Mapped[str] = mapped_column(Text)

    round: Mapped["RankedRound"] = relationship(back_populates="tasks")


class RankedMember(Base):
    """One row = one person in one round, with their result."""

    __tablename__ = "ranked_members"
    __table_args__ = (UniqueConstraint("round_id", "user_id"),)

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    round_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("ranked_rounds.id", ondelete="CASCADE"), index=True)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    # "joined" -> "started" (pressed Start) -> "submitted" (sent answers) -> "scored" (judged)
    status: Mapped[str] = mapped_column(String(20), default="joined", index=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    # Set while one request is asking the AI to judge these answers
    claimed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    points: Mapped[int | None] = mapped_column(nullable=True)
    # How many times they tried to paste. Pasting is blocked; this helps spot cheating.
    paste_attempts: Mapped[int] = mapped_column(default=0, server_default=text("0"))
    # Filled in when the round closes
    place: Mapped[int | None] = mapped_column(nullable=True)
    move: Mapped[str | None] = mapped_column(String(10), nullable=True)
    tier_before: Mapped[int]
    tier_after: Mapped[int | None] = mapped_column(nullable=True)
    is_practice: Mapped[bool] = mapped_column(default=False, server_default=text("false"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    round: Mapped["RankedRound"] = relationship(back_populates="members")
    user: Mapped["User"] = relationship()
    answers: Mapped[list["RankedAnswer"]] = relationship(back_populates="member", cascade="all, delete-orphan")


class RankedAnswer(Base):
    """One row = one person's written answer to one task, with the judge's score and feedback."""

    __tablename__ = "ranked_answers"
    __table_args__ = (UniqueConstraint("member_id", "task_id"),)

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    member_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("ranked_members.id", ondelete="CASCADE"), index=True)
    task_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("ranked_tasks.id", ondelete="CASCADE"), index=True)
    text: Mapped[str] = mapped_column(Text, default="")
    score: Mapped[int | None] = mapped_column(nullable=True)
    feedback: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    member: Mapped["RankedMember"] = relationship(back_populates="answers")
