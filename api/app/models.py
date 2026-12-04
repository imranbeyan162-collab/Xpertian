# api/app/models.py
import uuid
from datetime import datetime

from sqlalchemy import JSON, DateTime, ForeignKey, LargeBinary, String, UniqueConstraint, func, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.clock import phase_of
from app.database import Base


class User(Base):
    """One row in this table = one person's account."""

    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    email: Mapped[str] = mapped_column(String(320), unique=True, index=True)
    username: Mapped[str] = mapped_column(String(30), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    # The profile: what other people see about this person
    display_name: Mapped[str] = mapped_column(String(60), default="", server_default="")
    headline: Mapped[str] = mapped_column(String(120), default="", server_default="")
    bio: Mapped[str] = mapped_column(String(500), default="", server_default="")
    interests: Mapped[list[str]] = mapped_column(JSON, default=list, server_default=text("'[]'"))
    # The profile photo: a small square JPEG picture.
    # "deferred" means it is only loaded when someone actually asks for the picture.
    avatar: Mapped[bytes | None] = mapped_column(LargeBinary, nullable=True, deferred=True)
    has_avatar: Mapped[bool] = mapped_column(default=False, server_default=text("false"))
    # Goes up by one every time the photo changes, so browsers fetch the new one
    avatar_version: Mapped[int] = mapped_column(default=0, server_default=text("0"))
    # The last moment this person did anything in the app. Used for the green "online" dot.
    last_seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    @property
    def avatar_url(self) -> str | None:
        """Where the website can load this person's photo, or None if they have none."""
        if not self.has_avatar:
            return None
        return f"/people/u/{self.username}/avatar?v={self.avatar_version}"


class Connection(Base):
    """One row = one connection request between two people.
    It starts as "pending" and becomes "accepted" when the other person agrees."""

    __tablename__ = "connections"
    # The same person can't send the same request twice
    __table_args__ = (UniqueConstraint("requester_id", "addressee_id"),)

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    # The person who asked
    requester_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    # The person who was asked
    addressee_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    status: Mapped[str] = mapped_column(String(20), default="pending")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class Challenge(Base):
    """One row = one challenge that somebody created."""

    __tablename__ = "challenges"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    owner_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    title: Mapped[str] = mapped_column(String(120))
    duration_seconds: Mapped[int]
    # The short code people type or click to join, like "K7MQ2X"
    join_code: Mapped[str] = mapped_column(String(8), unique=True, index=True)
    # "draft" while people gather in the lobby, "live" once the host presses Start
    status: Mapped[str] = mapped_column(String(20), default="draft")
    # The moment the host pressed Start. Empty until then.
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    owner: Mapped["User"] = relationship()
    questions: Mapped[list["Question"]] = relationship(
        back_populates="challenge",
        cascade="all, delete-orphan",
        order_by="Question.position",
    )
    participants: Mapped[list["Participant"]] = relationship(
        back_populates="challenge",
        cascade="all, delete-orphan",
        order_by="Participant.joined_at",
    )

    @property
    def question_count(self) -> int:
        return len(self.questions)

    @property
    def phase(self) -> str:
        """"waiting" before the start, "live" while it runs, "finished" after."""
        return phase_of(self)


class Question(Base):
    """One row = one question inside a challenge."""

    __tablename__ = "questions"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    challenge_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("challenges.id", ondelete="CASCADE"), index=True
    )
    position: Mapped[int]
    text: Mapped[str] = mapped_column(String(500))
    options: Mapped[list[str]] = mapped_column(JSON)
    # Which option is right: 0 means the first one, 1 the second, and so on
    correct_index: Mapped[int]

    challenge: Mapped["Challenge"] = relationship(back_populates="questions")


class Participant(Base):
    """One row = one person who joined one challenge."""

    __tablename__ = "participants"
    # A person can only join the same challenge once
    __table_args__ = (UniqueConstraint("challenge_id", "user_id"),)

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    challenge_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("challenges.id", ondelete="CASCADE"), index=True
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    # Not used yet. A player's score is counted from their answers.
    score: Mapped[int] = mapped_column(default=0)
    joined_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    challenge: Mapped["Challenge"] = relationship(back_populates="participants")
    user: Mapped["User"] = relationship()
    answers: Mapped[list["Answer"]] = relationship(
        back_populates="participant", cascade="all, delete-orphan"
    )


class Answer(Base):
    """One row = one player's answer to one question."""

    __tablename__ = "answers"
    # A player can only answer each question once
    __table_args__ = (UniqueConstraint("participant_id", "question_id"),)

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    participant_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("participants.id", ondelete="CASCADE"), index=True
    )
    question_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("questions.id", ondelete="CASCADE"), index=True
    )
    chosen_index: Mapped[int]
    is_correct: Mapped[bool]
    answered_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    participant: Mapped["Participant"] = relationship(back_populates="answers")


class Invitation(Base):
    """One row = one invitation for one person to join one challenge."""

    __tablename__ = "invitations"
    # A person is only invited to the same challenge once
    __table_args__ = (UniqueConstraint("challenge_id", "invitee_id"),)

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    challenge_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("challenges.id", ondelete="CASCADE"), index=True
    )
    # The person who sent it
    inviter_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    # The person who received it
    invitee_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    # "pending", "accepted" or "declined"
    status: Mapped[str] = mapped_column(String(20), default="pending")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    challenge: Mapped["Challenge"] = relationship()
    inviter: Mapped["User"] = relationship(foreign_keys=[inviter_id])
