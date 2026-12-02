from datetime import UTC, date, datetime

from flask_login import UserMixin
from sqlalchemy import JSON, ForeignKey, String, Text, UniqueConstraint, false, true
from sqlalchemy.dialects.mysql import MEDIUMTEXT
from sqlalchemy.orm import Mapped, mapped_column, relationship

from bybe.extensions import db

LONG_TEXT = Text().with_variant(MEDIUMTEXT(), "mysql")  # up to 16 MB on MySQL


def utc_now():
    """Current time in UTC, without timezone info (stored as plain UTC)."""
    return datetime.now(UTC).replace(tzinfo=None)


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
    # Progress (DEC-029): XP is never removed; streak days are calendar days in Manila
    total_xp: Mapped[int] = mapped_column(default=0, server_default="0")
    streak: Mapped[int] = mapped_column(default=0, server_default="0")
    best_streak: Mapped[int] = mapped_column(default=0, server_default="0")
    last_study_day: Mapped[date | None]  # the Manila day of the last finished session
    # The rank shown (0 = Kindergarten, an index into RANKS) and, while the total Mastery Points
    # are below it, the day that started (it drops one tier after RANK_DOWN_DAYS)
    rank_index: Mapped[int] = mapped_column(default=0, server_default="0")
    rank_below_since: Mapped[date | None]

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
    # One of SUBJECT_AREAS (DEC-029): titles such as "Undergraduate in Databases" come from it
    subject_area: Mapped[str] = mapped_column(
        String(40), default="General Computing", server_default="General Computing"
    )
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
            "subject_area": self.subject_area,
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
    study_module_id: Mapped[int] = mapped_column(ForeignKey("study_module.id", ondelete="CASCADE"))
    position: Mapped[int]
    title: Mapped[str] = mapped_column(String(200))
    content: Mapped[str] = mapped_column(LONG_TEXT)
    key_terms: Mapped[list[str]] = mapped_column(JSON, default=list)
    # The same words arranged for reading in the concept pop-up (DEC-041): headings, paragraphs,
    # lists, and code. None for concepts saved before it (one is then guessed when shown).
    reading: Mapped[list[dict] | None] = mapped_column(JSON)
    # Lino's seatwork questions, written once from the concept's text (DEC-028); None until then.
    # Not part of to_dict(), because each question carries its answer.
    seatwork_questions: Mapped[list[dict] | None] = mapped_column(JSON)
    # Ticked in the Library (DEC-029): an unticked concept is never planned or reviewed, but can
    # still be taught by hand. New concepts are ticked.
    included: Mapped[bool] = mapped_column(default=True, server_default=true())

    study_module: Mapped[StudyModule] = relationship(back_populates="concepts")

    def to_dict(self):
        return {
            "id": self.id,
            "position": self.position,
            "title": self.title,
            "content": self.content,
            "key_terms": self.key_terms,
            "included": self.included,
        }


class PoolModule(db.Model):
    """A module in a student's Active Pool (DEC-029): the modules they are studying now.

    Removing a module from the pool deletes this row; the module stays in the Library.
    """

    __tablename__ = "pool_module"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("user.id", ondelete="CASCADE"))
    study_module_id: Mapped[int] = mapped_column(
        ForeignKey("study_module.id", ondelete="CASCADE"), unique=True
    )
    added_at: Mapped[datetime] = mapped_column(default=utc_now)

    study_module: Mapped[StudyModule] = relationship()


class TeachingSession(db.Model):
    """A teaching session: one or more lessons, then Lino's seatwork and grading (DEC-026)."""

    __tablename__ = "teaching_session"

    id: Mapped[int] = mapped_column(primary_key=True)
    # The student who owns it; None only for data from before accounts (see `flask claim-data`)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("user.id", ondelete="CASCADE"))
    created_at: Mapped[datetime] = mapped_column(default=utc_now)
    finished_at: Mapped[datetime | None]  # set when the seatwork has been graded
    results: Mapped[dict | None] = mapped_column(JSON)  # the grading results; None until then
    # The session builder's plan, saved when the session starts so a refresh doesn't change it.
    # None for sessions from before the session builder (step 5.4)
    plan: Mapped[dict | None] = mapped_column(JSON)
    # The Knowledge Check before seatwork (DEC-031 item 3): the student's one question, Lino's
    # answer, and the reply, if any. None until asked (and when skipped)
    knowledge_check: Mapped[dict | None] = mapped_column(JSON)

    attempts: Mapped[list["TeachingAttempt"]] = relationship(
        back_populates="teaching_session",
        order_by="TeachingAttempt.id",
        cascade="all, delete-orphan",
    )
    xp_award: Mapped["XPAward | None"] = relationship(back_populates="teaching_session")
    # Lino Tries It (DEC-042, DEC-043): his attempts and the student's picks, oldest first
    tries: Mapped[list["LinoTry"]] = relationship(
        back_populates="teaching_session",
        order_by="LinoTry.id",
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
            "plan": self.plan,
            "lessons": [attempt.to_dict() for attempt in self.attempts],
            "results": self.results,
            "progress": self.xp_award.to_dict() if self.xp_award else None,
            "knowledge_check": self.knowledge_check,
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


class LinoTry(db.Model):
    """Lino Tries It (DEC-042 item 4, a detour inside the chat by DEC-043): Lino's attempt at a
    concept the student taught him (a table, code, or a flowchart) with one mistake, and the
    student's picks while spotting it. Picking is not teaching (DEC-042 item 5), so it is kept
    here rather than as a lesson."""

    __tablename__ = "lino_try"

    id: Mapped[int] = mapped_column(primary_key=True)
    teaching_session_id: Mapped[int] = mapped_column(
        ForeignKey("teaching_session.id", ondelete="CASCADE")
    )
    concept_id: Mapped[int] = mapped_column(ForeignKey("concept.id", ondelete="CASCADE"))
    # False when no table, code, or flowchart suits the concept: nothing is shown
    fits: Mapped[bool] = mapped_column(default=True)
    # Lino's first attempt, the mistake, the hint, and the fixed version (bybe/lessons/tries.py)
    content: Mapped[dict] = mapped_column(JSON, default=dict)
    picks: Mapped[list] = mapped_column(JSON, default=list)  # the student's picks, in order
    solved: Mapped[bool] = mapped_column(default=False)  # the mistake was spotted (or shown)
    skipped: Mapped[bool] = mapped_column(default=False)  # "Skip this"
    created_at: Mapped[datetime] = mapped_column(default=utc_now)

    teaching_session: Mapped[TeachingSession] = relationship(back_populates="tries")
    concept: Mapped[Concept] = relationship()


class ConceptProgress(db.Model):
    """Lino's memory of one concept a student has taught (DEC-029): its place on the review ladder.

    Created the first time the concept is graded and updated each time a session grading it is
    finished. Days are calendar days in Manila.
    """

    __tablename__ = "concept_progress"
    __table_args__ = (
        UniqueConstraint("user_id", "concept_id", name="uq_concept_progress_user_concept"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("user.id", ondelete="CASCADE"))
    concept_id: Mapped[int] = mapped_column(ForeignKey("concept.id", ondelete="CASCADE"))
    step: Mapped[int]  # 0 to 4: the place on the ladder (REVIEW_LADDER_DAYS)
    next_review_on: Mapped[date]  # due for review on this day or later
    last_graded_on: Mapped[date]
    times_graded: Mapped[int] = mapped_column(default=0)
    last_correct: Mapped[int]  # the last seatwork score: correct out of the judged answers
    last_out_of: Mapped[int]
    # What Lino still needed after the last session: wrong ideas, unsure ideas, missing points,
    # and unexplained terms. The session builder uses it to pick reviews (step 5.4).
    open_needs: Mapped[dict] = mapped_column(JSON, default=dict)
    # The day it was set aside (unticked, or its module not in the pool); None while active.
    # Its Mastery Points are frozen for 30 days from this day, then fade slowly (step 5.5)
    set_aside_on: Mapped[date | None]
    updated_at: Mapped[datetime] = mapped_column(default=utc_now, onupdate=utc_now)

    concept: Mapped[Concept] = relationship()

    @property
    def has_wrong_idea(self):
        return bool(self.open_needs.get("wrong_ideas"))

    def to_dict(self):
        return {
            "concept_id": self.concept_id,
            "step": self.step,
            "next_review_on": self.next_review_on.isoformat(),
            "last_graded_on": self.last_graded_on.isoformat(),
            "times_graded": self.times_graded,
            "last_score": {"correct": self.last_correct, "out_of": self.last_out_of},
            "open_needs": self.open_needs,
            "set_aside_on": self.set_aside_on.isoformat() if self.set_aside_on else None,
        }


class Title(db.Model):
    """A title a student has earned in a subject area, such as "Undergraduate in Databases".

    Titles are never lost (DEC-029): below its level for TITLE_RUSTY_DAYS days in a row, a title
    becomes rusty, and it is polished again as soon as the area's Mastery Points are back.
    """

    __tablename__ = "title"
    __table_args__ = (UniqueConstraint("user_id", "subject_area", name="uq_title_user_area"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("user.id", ondelete="CASCADE"))
    subject_area: Mapped[str] = mapped_column(String(40))
    level: Mapped[int]  # the best level reached: an index into TITLE_LEVELS (0 = Undergraduate)
    earned_on: Mapped[date]  # when this level was reached
    below_since: Mapped[date | None]  # below its level since (a warning); None when at its level
    rusty_since: Mapped[date | None]  # rusty since; None when polished


class XPAward(db.Model):
    """The XP a student earned for one finished session, with a snapshot of their progress then.

    One row per finished session (the XP ledger, DEC-029). The snapshot lets a finished session
    always show what was celebrated, even if the rules change later.
    """

    __tablename__ = "xp_award"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("user.id", ondelete="CASCADE"))
    # Kept (as None) if the session is ever deleted: earned XP is never taken away
    teaching_session_id: Mapped[int | None] = mapped_column(
        ForeignKey("teaching_session.id", ondelete="SET NULL"), unique=True
    )
    manila_day: Mapped[date]
    teaching_xp: Mapped[int]
    seatwork_xp: Mapped[int]
    improvement_xp: Mapped[int]
    base_xp: Mapped[int]
    doubled: Mapped[bool]  # the first finished session of that Manila day
    xp_awarded: Mapped[int]
    total_xp_after: Mapped[int]
    level_before: Mapped[int]
    level_after: Mapped[int]
    lino_stage_before: Mapped[str] = mapped_column(String(20))
    lino_stage_after: Mapped[str] = mapped_column(String(20))
    streak_after: Mapped[int]
    best_streak_after: Mapped[int]
    # The rank before and after (names), for a "Rank up!" moment. Empty for older sessions
    rank_before: Mapped[str] = mapped_column(String(40), default="", server_default="")
    rank_after: Mapped[str] = mapped_column(String(40), default="", server_default="")
    ranked_up: Mapped[bool] = mapped_column(default=False, server_default=false())
    # Title moments: [{"title", "event": "new", "upgraded", or "polished"}]; None for older ones
    title_events: Mapped[list[dict] | None] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(default=utc_now)

    teaching_session: Mapped[TeachingSession | None] = relationship(back_populates="xp_award")

    def to_dict(self):
        """The progress block shown after finishing a session."""
        return {
            "xp": {
                "teaching": self.teaching_xp,
                "seatwork": self.seatwork_xp,
                "improvement": self.improvement_xp,
                "base": self.base_xp,
                "doubled": self.doubled,
                "awarded": self.xp_awarded,
            },
            "total_xp": self.total_xp_after,
            "level": {
                "before": self.level_before,
                "after": self.level_after,
                "leveled_up": self.level_after > self.level_before,
            },
            "lino": {
                "before": self.lino_stage_before,
                "after": self.lino_stage_after,
                "grew": self.lino_stage_after != self.lino_stage_before,
            },
            "streak": {
                "days": self.streak_after,
                "best": self.best_streak_after,
                # The streak changes only with the first finished session of a Manila day (the
                # one that is doubled), so only that session shows a streak moment
                "counted_today": self.doubled,
            },
            "rank": {
                "before": self.rank_before,
                "after": self.rank_after,
                "ranked_up": self.ranked_up,
            },
            "titles": self.title_events or [],
        }
