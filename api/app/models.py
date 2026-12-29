# api/app/models.py
import uuid
from datetime import datetime

from sqlalchemy import JSON, DateTime, ForeignKey, Index, LargeBinary, String, UniqueConstraint, func, text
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
    # The field this person plays in, like "medicine" (see fields.py). Empty until they pick one.
    field: Mapped[str] = mapped_column(String(30), default="", server_default="")
    # What they typed when their field isn't in our list, so we know which fields to add
    field_other: Mapped[str] = mapped_column(String(60), default="", server_default="")
    # The profile photo: a small square JPEG picture.
    # "deferred" means it is only loaded when someone actually asks for the picture.
    avatar: Mapped[bytes | None] = mapped_column(LargeBinary, nullable=True, deferred=True)
    has_avatar: Mapped[bool] = mapped_column(default=False, server_default=text("false"))
    # Goes up by one every time the photo changes, so browsers fetch the new one
    avatar_version: Mapped[int] = mapped_column(default=0, server_default=text("0"))
    # The last moment this person did anything in the app. Used for the green "online" dot.
    last_seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    # The end of their personal invite link. Empty until they first ask for it.
    invite_code: Mapped[str | None] = mapped_column(String(20), unique=True, index=True, nullable=True)
    # Whose link they signed up with
    invited_by_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), index=True, nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    @property
    def avatar_url(self) -> str | None:
        """Where the website can load this person's photo, or None if they have none."""
        if not self.has_avatar:
            return None
        return f"/people/u/{self.username}/avatar?v={self.avatar_version}"


class SignInTry(Base):
    """One row = one try to log in. They're thrown away after a few minutes (see sign_in_tries.py)."""

    __tablename__ = "sign_in_tries"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    # A fingerprint of the email they typed, never the email itself
    key: Mapped[str] = mapped_column(String(64), index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )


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
    # The most time one player can take: the clocks of all the questions together. A guess until the start.
    duration_seconds: Mapped[int]
    # The short code people type or click to join, like "K7MQ2X"
    join_code: Mapped[str] = mapped_column(String(8), unique=True, index=True)
    # "draft" while people gather in the lobby, "live" once the host presses Start
    status: Mapped[str] = mapped_column(String(20), default="draft")
    # The moment the host pressed Start. Empty until then.
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    # The field it counts for: the host's field when it was made, like "medicine".
    # Empty when the host had no field that gives points.
    field: Mapped[str] = mapped_column(String(30), default="", server_default="")
    # Not used any more. Only questions from our bank give points now.
    fits_field: Mapped[bool] = mapped_column(default=True, server_default=text("true"))
    # Where the questions come from: "bank" (ours, picked at the start), "topic" (the AI wrote them
    # about the host's own topic) or, in older challenges, "photo"
    source: Mapped[str] = mapped_column(String(20), default="topic", server_default="topic")
    # For the bank: the level of the questions, 1 to 10. It follows from the players' points and is set at the start.
    level: Mapped[int] = mapped_column(default=0, server_default=text("0"))
    # For the bank: how many questions to pick when the host presses Start
    planned_count: Mapped[int] = mapped_column(default=0, server_default=text("0"))
    # Decided when the host presses Start: whether this challenge gives points
    gives_points: Mapped[bool | None] = mapped_column(nullable=True)
    # Why it's just for fun, when it is
    points_note: Mapped[str] = mapped_column(String(200), default="", server_default="")
    # When the points were handed out. Empty until then, and set exactly once.
    settled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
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
        # Questions from the bank aren't picked until the start
        return len(self.questions) or self.planned_count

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
    # The options to choose from. Empty when players type a number instead.
    options: Mapped[list[str]] = mapped_column(JSON)
    # Which option is right: 0 means the first one, 1 the second, and so on
    correct_index: Mapped[int | None] = mapped_column(nullable=True)
    # The right number, like "3/4", when players type their answer
    answer: Mapped[str] = mapped_column(String(80), default="", server_default="")
    # How long each player gets for it. 0 in older challenges, which had one clock for everything.
    seconds: Mapped[int] = mapped_column(default=0, server_default="0")
    # Which bank item it came from. Empty for questions about the host's own topic.
    bank_key: Mapped[str] = mapped_column(String(80), default="", server_default="")
    # What the website draws with it, see app/recipes/drawing.py. Empty for questions without a drawing.
    drawing: Mapped[dict | None] = mapped_column(JSON(none_as_null=True), nullable=True)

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
    # The option they picked, or the number they typed. Both empty when they passed or ran out of time.
    chosen_index: Mapped[int | None] = mapped_column(nullable=True)
    typed: Mapped[str] = mapped_column(String(40), default="", server_default="")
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


class FieldScore(Base):
    """One row = one person's points in one field, like Medicine."""

    __tablename__ = "field_scores"
    # One row per person per field
    __table_args__ = (UniqueConstraint("user_id", "field"),)

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    field: Mapped[str] = mapped_column(String(30))
    points: Mapped[int] = mapped_column(default=0, server_default=text("0"))
    # Challenges that gave points, and how many of them this person won
    played: Mapped[int] = mapped_column(default=0, server_default=text("0"))
    won: Mapped[int] = mapped_column(default=0, server_default=text("0"))
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class PointsEntry(Base):
    """One row = what one challenge did to one person's points. Written once, never changed."""

    __tablename__ = "points_entries"
    # A challenge changes each person's points only once
    __table_args__ = (UniqueConstraint("challenge_id", "user_id"),)

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    challenge_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("challenges.id", ondelete="CASCADE"), index=True
    )
    field: Mapped[str] = mapped_column(String(30))
    # Players who tied have the same place
    place: Mapped[int]
    players: Mapped[int]
    # How much this person's points went up or down, and where they ended
    change: Mapped[int]
    total: Mapped[int]
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )


class BankItem(Base):
    """One row = one thing we can ask about: a recipe at one level, or one written question."""

    __tablename__ = "bank_items"

    # "divisors:5" is the recipe "divisors" at level 5. "ai:..." is a question the AI wrote.
    key: Mapped[str] = mapped_column(String(80), primary_key=True)
    # "code", "ai" or "expert"
    maker: Mapped[str] = mapped_column(String(20), index=True)
    area: Mapped[str] = mapped_column(String(20))
    # Where it sits from 1 to 10. It starts as our guess and moves as people play.
    difficulty: Mapped[float]
    # How many times players answered it, and how many of those were right
    tries: Mapped[int] = mapped_column(default=0, server_default=text("0"))
    rights: Mapped[int] = mapped_column(default=0, server_default=text("0"))
    # How many players said something is wrong with it
    reports: Mapped[int] = mapped_column(default=0, server_default=text("0"))
    # True when it isn't used any more, for example after reports
    retired: Mapped[bool] = mapped_column(default=False, server_default=text("false"))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    # The question and its answer. Empty for recipes, which make a new one every time.
    # (These come last because the name "text" hides the text() helper used above.)
    text: Mapped[str] = mapped_column(String(500), default="", server_default="")
    answer: Mapped[str] = mapped_column(String(80), default="", server_default="")


class SeenQuestion(Base):
    """One row = one person has seen one question, so they never get it again."""

    __tablename__ = "seen_questions"

    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    # A short fingerprint of the question's text
    mark: Mapped[str] = mapped_column(String(32), primary_key=True)
    seen_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class QuestionReport(Base):
    """One row = one player says something is wrong with one question."""

    __tablename__ = "question_reports"
    # A person can report the same question once
    __table_args__ = (
        UniqueConstraint("user_id", "question_id"),
        Index("ix_question_reports_bank_key", "bank_key"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    question_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("questions.id", ondelete="CASCADE"), index=True
    )
    bank_key: Mapped[str] = mapped_column(String(80), default="", server_default="")
    # "wrong_answer", "unclear" or "other"
    reason: Mapped[str] = mapped_column(String(20))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )


class BankRun(Base):
    """One row = one time the AI wrote questions for the bank: how many it wrote, and how many were good enough."""

    __tablename__ = "bank_runs"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    level: Mapped[int]
    written: Mapped[int] = mapped_column(default=0, server_default=text("0"))
    kept: Mapped[int] = mapped_column(default=0, server_default=text("0"))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )
