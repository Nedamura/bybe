"""Teaching sessions: teach Lino lessons, then finish with his seatwork and grading (DEC-028).

The routes in bybe/routes/sessions.py call these functions and turn their errors into replies.
"""

from dataclasses import dataclass

from sqlalchemy import func

from bybe.ai.exceptions import AIServiceUnavailable
from bybe.ai.gemini_listener import create_lino_listener
from bybe.ai.gemini_seatwork import create_grader, create_question_writer
from bybe.extensions import db
from bybe.lessons.exceptions import LessonError
from bybe.lessons.free_checks import check_explanation
from bybe.lessons.grading import grade_session
from bybe.lessons.listening import listen_to_explanation
from bybe.models import TeachingAttempt, TeachingSession, utc_now
from bybe.progress.awards import award_session, mastery_at_finish
from bybe.progress.memory import remember_session
from bybe.progress.pool import is_active, pool_module_ids

LESSON_TYPES = ("feynman",)  # the other lesson types come in Phase 6 (DEC-027)


class SessionFinished(LessonError):
    """The session has already been graded, so no more lessons can be added."""


class SessionFull(LessonError):
    """The session has reached the most lessons allowed (SESSION_MAX_LESSONS)."""


class NotInPool(LessonError):
    """The concept is unticked or its module is not in the Active Pool, so it can't be taught."""


@dataclass
class LessonServices:
    """The Gemini helpers lessons need, built once when the app starts."""

    listener: object  # GeminiListener
    question_writer: object  # GeminiQuestionWriter
    grader: object  # GeminiGrader


def create_lesson_services(config):
    return LessonServices(
        listener=create_lino_listener(config),
        question_writer=create_question_writer(config),
        grader=create_grader(config),
    )


def teach_lesson(teaching_session, concept, explanation, services, config):
    """Run the free checks, let Lino listen, and save the lesson. Returns the TeachingAttempt.

    Raises ExplanationRejected (nothing saved), SessionFinished, SessionFull, NotInPool, or
    AIServiceUnavailable
    (nothing saved; the student can try again).
    """
    if teaching_session.is_finished:
        raise SessionFinished(
            "SESSION_FINISHED",
            "This session is already finished. Start a new session to keep teaching Lino.",
        )
    limit = config["SESSION_MAX_LESSONS"]
    if len(teaching_session.attempts) >= limit:
        raise SessionFull(
            "SESSION_FULL",
            f"This session already has {limit} lessons. Finish it to see how Lino does!",
        )
    # All teaching happens in the Active Pool (DEC-029, "simpler Library and Active Pool")
    if not is_active(concept, pool_module_ids(teaching_session.user_id)):
        raise NotInPool(
            "NOT_IN_POOL",
            "Lino can only learn concepts from your Active Pool. Add this module (with the "
            "concept ticked) to your Active Pool to teach it.",
        )

    checked = check_explanation(explanation, concept.content, config)
    heard = listen_to_explanation(services.listener, concept, checked.text)

    attempt = TeachingAttempt(
        teaching_session=teaching_session,
        concept=concept,
        lesson_type="feynman",
        explanation=checked.text,
        lino_reaction=heard.reaction,
        needs=heard.needs,
        simplicity=heard.simplicity,
    )
    db.session.add(attempt)
    db.session.commit()
    return attempt


def finish_session(teaching_session, services, config):
    """Grade Lino's seatwork, award progress, and save both. A finished session is returned as is.

    Raises LessonError (NO_LESSONS) or AIServiceUnavailable. If grading fails, the session stays
    open, but any seatwork questions written on the way are saved, so they are not written again.
    """
    # Lock the session's row until this finish commits, so a second "finish" sent at the same
    # moment waits, then sees the session finished and returns the saved results (instead of
    # grading twice). Rereads the row too. SQLite, used in most tests, has no row locks.
    db.session.execute(
        db.select(TeachingSession)
        .where(TeachingSession.id == teaching_session.id)
        .with_for_update()
        .execution_options(populate_existing=True)
    ).scalar_one()  # reading the row is what refreshes teaching_session
    if teaching_session.is_finished:
        # Nothing to save: end the transaction (releasing the lock), so the saved results are
        # read fresh, including what another finish just committed
        db.session.commit()
        return teaching_session
    if not teaching_session.attempts:
        raise LessonError("NO_LESSONS", "Teach Lino at least one concept before finishing.")

    try:
        results = grade_session(
            teaching_session.attempts,
            services.question_writer,
            services.grader,
            times_graded_before,
        )
    except AIServiceUnavailable:
        db.session.commit()  # keep any new seatwork questions
        raise

    teaching_session.results = results
    teaching_session.finished_at = utc_now()
    # XP, streak, and Lino's growth (DEC-029), in the same commit as the results
    award = award_session(teaching_session, results, config, teaching_session.finished_at)
    # Lino's memory per concept (the review ladder). After award_session, which reads the
    # last scores it replaces
    remember_session(teaching_session, results, config, teaching_session.finished_at)
    # The rank and titles, from the Mastery Points after the ladder moved (step 5.5)
    mastery_at_finish(award, config, teaching_session.finished_at)
    db.session.commit()
    return teaching_session


def times_graded_before(concept):
    """How many finished sessions taught this concept, so its seatwork questions rotate."""
    return db.session.scalar(
        db.select(func.count(func.distinct(TeachingSession.id)))
        .join(TeachingSession.attempts)
        .where(
            TeachingAttempt.concept_id == concept.id,
            TeachingSession.finished_at.is_not(None),
        )
    )
