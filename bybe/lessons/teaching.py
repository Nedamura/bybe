"""Teaching sessions: teach Lino lessons, then finish with his seatwork and grading (DEC-028).

The routes in bybe/routes/sessions.py call these functions and turn their errors into replies.
"""

from dataclasses import dataclass

from sqlalchemy import func

from bybe.ai.exceptions import AIServiceUnavailable
from bybe.ai.gemini_listener import create_lino_listener
from bybe.ai.gemini_opener import create_opener
from bybe.ai.gemini_seatwork import create_grader, create_question_writer
from bybe.extensions import db
from bybe.lessons.exceptions import LessonError
from bybe.lessons.free_checks import check_explanation
from bybe.lessons.grading import grade_session
from bybe.lessons.listening import listen_to_explanation, still_believed
from bybe.models import TeachingAttempt, TeachingSession, User, utc_now
from bybe.progress.awards import award_session, mastery_at_finish
from bybe.progress.mastery import points_by_concept
from bybe.progress.memory import remember_session
from bybe.progress.pool import is_active, pool_module_ids
from bybe.progress.rules import manila_day

LESSON_TYPES = ("feynman",)  # the other lesson types come in Phase 6 (DEC-027)


class SessionFinished(LessonError):
    """The session has already been graded, so no more lessons can be added."""


class SessionFull(LessonError):
    """The session has reached the most concepts allowed (SESSION_MAX_LESSONS)."""


class ConversationFull(LessonError):
    """The student has sent the most messages allowed about this concept (LESSON_MAX_MESSAGES)."""


class NotInPool(LessonError):
    """The concept is unticked or its module is not in the Active Pool, so it can't be taught."""


@dataclass
class LessonServices:
    """The Gemini helpers lessons need, built once when the app starts."""

    listener: object  # GeminiListener
    question_writer: object  # GeminiQuestionWriter
    grader: object  # GeminiGrader
    opener: object = None  # GeminiOpener (DEC-040); None keeps the fixed opening lines


def create_lesson_services(config):
    return LessonServices(
        listener=create_lino_listener(config),
        question_writer=create_question_writer(config),
        grader=create_grader(config),
        opener=create_opener(config),
    )


def duck_name(teaching_session):
    """What the student named their duck, for messages ("Lino" for sessions without an owner)."""
    owner = db.session.get(User, teaching_session.user_id) if teaching_session.user_id else None
    return owner.lino_name if owner else "Lino"


def earlier_messages(teaching_session, concept):
    """The session's earlier messages about this concept, oldest first: the Teach Lino
    conversation so far (DEC-033 item 4)."""
    return [attempt for attempt in teaching_session.attempts if attempt.concept_id == concept.id]


def messages_left(teaching_session, concept, config):
    """How many more messages the student can send about this concept in this session."""
    sent = len(earlier_messages(teaching_session, concept))
    return max(config["LESSON_MAX_MESSAGES"] - sent, 0)


def teach_lesson(teaching_session, concept, explanation, services, config):
    """Run the free checks, let Lino listen, and save the message. Returns the TeachingAttempt.

    Each saved TeachingAttempt is one message. The first message about a concept in a session is
    the explanation; later ones are replies in the same Teach Lino conversation, which Lino hears
    together with the earlier turns, and which have a lower minimum (DEC-033 item 4).

    Raises ExplanationRejected (nothing saved), SessionFinished, SessionFull, ConversationFull,
    NotInPool, or AIServiceUnavailable (nothing saved; the student can try again).
    """
    name = duck_name(teaching_session)  # the student's name for their duck, in the messages
    if teaching_session.is_finished:
        raise SessionFinished(
            "SESSION_FINISHED",
            f"This session is already finished. Start a new session to keep teaching {name}.",
        )
    earlier = earlier_messages(teaching_session, concept)
    taught = {attempt.concept_id for attempt in teaching_session.attempts}
    limit = config["SESSION_MAX_LESSONS"]
    if not earlier and len(taught) >= limit:
        raise SessionFull(
            "SESSION_FULL",
            f"This session already has {limit} concepts. Finish it to see how {name} does!",
        )
    max_messages = config["LESSON_MAX_MESSAGES"]
    if len(earlier) >= max_messages:
        raise ConversationFull(
            "CONVERSATION_FULL",
            f"You've sent {name} {max_messages} messages about {concept.title} in this session. "
            "Move on to the next concept, or finish the session!",
        )
    # All teaching happens in the Active Pool (DEC-029, "simpler Library and Active Pool")
    if not is_active(concept, pool_module_ids(teaching_session.user_id)):
        raise NotInPool(
            "NOT_IN_POOL",
            f"{name} can only learn concepts from Studying Now. Add this module (with the "
            "concept ticked) to Studying Now to teach it.",
        )

    checked = check_explanation(explanation, concept.content, config, reply=bool(earlier))
    heard = listen_to_explanation(
        services.listener,
        concept,
        checked.text,
        earlier_turns=[(attempt.explanation, attempt.lino_reaction) for attempt in earlier],
        last=len(earlier) + 1 >= max_messages,
        earlier_topics=earlier[-1].needs.get("topics", {}) if earlier else None,
        earlier_wrong_ideas=still_believed(attempt.needs for attempt in earlier),
        notes_checked_before=[
            quote for attempt in earlier for quote in attempt.needs.get("notes_checked", [])
        ],
    )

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
        name = duck_name(teaching_session)
        raise LessonError("NO_LESSONS", f"Teach {name} at least one concept before finishing.")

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
    today = manila_day(teaching_session.finished_at)
    concept_ids = [concept["concept_id"] for concept in results["concepts"]]
    owner = teaching_session.user_id
    points_before = points_by_concept(owner, concept_ids, today, config) if owner else {}
    # XP, streak, and Lino's growth (DEC-029), in the same commit as the results
    award = award_session(teaching_session, results, config, teaching_session.finished_at)
    # Lino's memory per concept (the review ladder). After award_session, which reads the
    # last scores it replaces
    remember_session(teaching_session, results, config, teaching_session.finished_at)
    if owner:
        # Each concept's Mastery Points before and after, for its "+MP" on the Report Card
        # (DEC-042 item 6). A new dict, so the change is saved
        points_after = points_by_concept(owner, concept_ids, today, config)
        teaching_session.results = {
            **results,
            "concepts": [
                {
                    **concept,
                    "mastery_points": {
                        "before": points_before[concept["concept_id"]],
                        "after": points_after[concept["concept_id"]],
                    },
                }
                for concept in results["concepts"]
            ],
        }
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
