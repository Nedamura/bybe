from datetime import datetime, timezone

from flask_login import UserMixin
from sqlalchemy import JSON, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.dialects.mysql import MEDIUMTEXT
from sqlalchemy.orm import Mapped, mapped_column, relationship

from bybe.extensions import db

LONG_TEXT = Text().with_variant(MEDIUMTEXT(), "mysql")  # up to 16 MB on MySQL


def utc_now():
    """Current time in UTC, without timezone info (stored as plain UTC)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def iso_utc(moment):
    """A stored UTC time as text, such as "2026-11-25T08:30:00Z", or None."""
    return moment.isoformat() + "Z" if moment else None


class User(UserMixin, db.Model):
    """A student's account (DEC-029). The password is only ever stored as a hash."""

    __tablename__ = "user"

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(30), unique=True)  # stored in lowercase
    password_hash: Mapped[str] = mapped_column(String(255))
    lino_name: Mapped[str] = mapped_column(String(20), default="Lino")
    lino_color: Mapped[str] = mapped_column(String(20), default="yellow")
    created_at: Mapped[datetime] = mapped_column(default=utc_now)

    def to_dict(self):
        """The account as the app may show it. Never includes the password hash."""
        return {
            "id": self.id,
            "username": self.username,
            "lino": {"name": self.lino_name, "color": self.lino_color},
            "created_at": iso_utc(self.created_at),
        }


class StudyModule(db.Model):
    __tablename__ = "study_module"

    id: Mapped[int] = mapped_column(primary_key=True)
    # The student who owns it; None only for data from before accounts (see `flask claim-data`)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("user.id", ondelete="CASCADE"))
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str | None] = mapped_column(Text)
    content: Mapped[str] = mapped_column(LONG_TEXT)
    created_at: Mapped[datetime] = mapped_column(default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(default=utc_now, onupdate=utc_now)

    concepts: Mapped[list["Concept"]] = relationship(
        back_populates="study_module",
        order_by="Concept.position",
        cascade="all, delete-orphan",
    )
  
    def to_dict(self, include_concepts=False):
        data = {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "content": self.content,
            "created_at": self.created_at.isoformat() + "Z",
            "updated_at": self.updated_at.isoformat() + "Z",
        }
        if include_concepts:
            data["concepts"] = [concept.to_dict() for concept in self.concepts]
        return data


class Concept(db.Model):
    """One topic of a study module. Its content is exact text from the module (DEC-021)."""

    __tablename__ = "concept"
    __table_args__ = (
        UniqueConstraint("study_module_id", "position", name="uq_concept_module_position"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    study_module_id: Mapped[int] = mapped_column(
        ForeignKey("study_module.id", ondelete="CASCADE")
    )
    position: Mapped[int]
    title: Mapped[str] = mapped_column(String(200))
    content: Mapped[str] = mapped_column(LONG_TEXT)
    key_terms: Mapped[list[str]] = mapped_column(JSON, default=list)
    # Lino's seatwork questions, written once from the concept's text (DEC-028); None until then.
    # Not part of to_dict(), because each question carries its answer.
    seatwork_questions: Mapped[list[dict] | None] = mapped_column(JSON)

    study_module: Mapped[StudyModule] = relationship(back_populates="concepts")

    def to_dict(self):
        return {
            "id": self.id,
            "position": self.position,
            "title": self.title,
            "content": self.content,
            "key_terms": self.key_terms,
        }


class TeachingSession(db.Model):
    """A teaching session: one or more lessons, then Lino's seatwork and grading (DEC-026)."""

    __tablename__ = "teaching_session"

    id: Mapped[int] = mapped_column(primary_key=True)
    # The student who owns it; None only for data from before accounts (see `flask claim-data`)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("user.id", ondelete="CASCADE"))
    created_at: Mapped[datetime] = mapped_column(default=utc_now)
    finished_at: Mapped[datetime | None]  # set when the seatwork has been graded
    results: Mapped[dict | None] = mapped_column(JSON)  # the grading results; None until then

    attempts: Mapped[list["TeachingAttempt"]] = relationship(
        back_populates="teaching_session",
        order_by="TeachingAttempt.id",
        cascade="all, delete-orphan",
    )

    @property
    def is_finished(self):
        return self.finished_at is not None

    def to_dict(self):
        return {
            "id": self.id,
            "created_at": iso_utc(self.created_at),
            "finished_at": iso_utc(self.finished_at),
            "lessons": [attempt.to_dict() for attempt in self.attempts],
            "results": self.results,
        }


class TeachingAttempt(db.Model):
    """One lesson: the student's explanation of a concept, and what Lino heard (DEC-028)."""

    __tablename__ = "teaching_attempt"

    id: Mapped[int] = mapped_column(primary_key=True)
    teaching_session_id: Mapped[int] = mapped_column(
        ForeignKey("teaching_session.id", ondelete="CASCADE")
    )
    concept_id: Mapped[int] = mapped_column(ForeignKey("concept.id", ondelete="CASCADE"))
    lesson_type: Mapped[str] = mapped_column(String(30))  # "feynman" for now (DEC-025, DEC-027)
    explanation: Mapped[str] = mapped_column(Text)  # the sanitised explanation (at most 600 words)
    lino_reaction: Mapped[str] = mapped_column(Text)
    # What Lino still needs: wrong ideas, unsure ideas, missing points, unexplained terms
    needs: Mapped[dict] = mapped_column(JSON, default=dict)
    simplicity: Mapped[float | None]  # a note for the student only, never used for rewards
    created_at: Mapped[datetime] = mapped_column(default=utc_now)

    teaching_session: Mapped[TeachingSession] = relationship(back_populates="attempts")
    concept: Mapped[Concept] = relationship()

    def to_dict(self):
        return {
            "id": self.id,
            "concept_id": self.concept_id,
            "concept_title": self.concept.title,  # shown at the top while teaching (Phase 7)
            "lesson_type": self.lesson_type,
            "explanation": self.explanation,
            "lino_reaction": self.lino_reaction,
            "needs": self.needs,
            "simplicity": self.simplicity,
            "created_at": iso_utc(self.created_at),
        }
