"""Teaching sessions: teach Lino lessons, then finish with his seatwork and grading (DEC-028).

The routes in bybe/routes/sessions.py call these functions and turn their errors into replies.
"""

from dataclasses import dataclass

from sqlalchemy import func

from bybe.ai.exceptions import AIServiceUnavailable
from bybe.ai.gemini_analogy import create_analogy_reader
from bybe.ai.gemini_check import create_checker
from bybe.ai.gemini_jargon import create_jargon_buster
from bybe.ai.gemini_listener import create_lino_listener
from bybe.ai.gemini_opener import create_opener
from bybe.ai.gemini_tries import create_trier
from bybe.ai.gemini_seatwork import create_grader, create_question_writer
from bybe.extensions import db
from bybe.lessons.exceptions import LessonError
from bybe.lessons.analogy import check_analogy_name, read_analogy
from bybe.lessons.detours import BUILT_DETOURS, concept_history, detour_for, detours_in
from bybe.lessons.free_checks import check_explanation
from bybe.lessons.grading import grade_session
from bybe.lessons.jargon import listen_to_jargon
from bybe.lessons.knowledge_check import ask_lino, check_to_reply_to, save_reply
from bybe.lessons.lesson_kinds import TEACH_LINO, latest_teach_needs, teach_lino_messages
from bybe.lessons.listening import listen_to_explanation, still_believed
from bybe.lessons.tries import choices_of, pick, start_try
from bybe.models import Concept, TeachingAttempt, TeachingSession, User, utc_now
from bybe.progress.awards import award_session, mastery_at_finish
from bybe.progress.mastery import points_by_concept
from bybe.progress.memory import remember_session
from bybe.progress.pool import is_active, pool_module_ids
from bybe.progress.rules import manila_day

# Teach Lino ("feynman") and the follow-ups built so far (DEC-042; Phase 6 adds the others)
LESSON_TYPES = (TEACH_LINO, "jargon", "analogy")


class SessionFinished(LessonError):
    """The session has already been graded, so no more lessons can be added."""


class SessionFull(LessonError):
    """The session has reached the most concepts allowed (SESSION_MAX_LESSONS)."""


class ConversationFull(LessonError):
    """The student has sent the most messages allowed about this concept (LESSON_MAX_MESSAGES)."""


class NotInPool(LessonError):
    """The concept is unticked or its module is not in the Active Pool, so it can't be taught."""


class NoFollowUp(LessonError):
    """Lino isn't leading the student into this detour for the concept now (DEC-043)."""


@dataclass
class LessonServices:
    """The Gemini helpers lessons need, built once when the app starts."""

    listener: object  # GeminiListener
    question_writer: object  # GeminiQuestionWriter
    grader: object  # GeminiGrader
    opener: object = None  # GeminiOpener (DEC-040); None keeps the fixed opening lines
    jargon_buster: object = None  # GeminiJargonBuster (DEC-042)
    checker: object = None  # GeminiChecker, for the Knowledge Check (DEC-031 item 3)
    analogy_reader: object = None  # GeminiAnalogyReader, for Analogy Craft (DEC-042)
    trier: object = None  # GeminiTrier, for Lino Tries It (DEC-042)


def create_lesson_services(config):
    return LessonServices(
        listener=create_lino_listener(config),
        question_writer=create_question_writer(config),
        grader=create_grader(config),
        opener=create_opener(config),
        jargon_buster=create_jargon_buster(config),
        checker=create_checker(config),
        analogy_reader=create_analogy_reader(config),
        trier=create_trier(config),
    )


def duck_name(teaching_session):
    """What the student named their duck, for messages ("Lino" for sessions without an owner)."""
    owner = db.session.get(User, teaching_session.user_id) if teaching_session.user_id else None
    return owner.lino_name if owner else "Lino"


def earlier_messages(teaching_session, concept):
    """The session's earlier messages about this concept, oldest first: the Teach Lino
    conversation so far (DEC-033 item 4), with any follow-up's messages (DEC-042)."""
    return [attempt for attempt in teaching_session.attempts if attempt.concept_id == concept.id]


def messages_left(teaching_session, concept, config):
    """How many more Teach Lino messages the student can send about this concept in this
    session (a follow-up's messages have their own limit)."""
    sent = len(teach_lino_messages(earlier_messages(teaching_session, concept)))
    return max(config["LESSON_MAX_MESSAGES"] - sent, 0)


def concept_names(concept):
    """The concept's title and key terms: words a student needs to explain it, which the copy
    check doesn't count as copying (DEC-028 amendment, 2026-12-03)."""
    return [concept.title, *(concept.key_terms or [])]


def teach_lesson(teaching_session, concept, explanation, services, config, extra_turn=None):
    """Run the free checks, let Lino listen, and save the message. Returns the TeachingAttempt.

    Each saved TeachingAttempt is one message. The first message about a concept in a session is
    the explanation; later ones are replies in the same Teach Lino conversation, which Lino hears
    together with the earlier turns, and which have a lower minimum (DEC-033 item 4). A
    follow-up's messages (Jargon Buster) are part of the conversation Lino hears, but don't count
    towards LESSON_MAX_MESSAGES.

    extra_turn: (the student's Knowledge Check question, Lino's answer) for the reply to a
    Knowledge Check (DEC-031 item 3): Lino hears that exchange just before the reply, and the
    reply is one extra message, allowed beyond the limit and the last before seatwork.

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
    sent = len(teach_lino_messages(earlier))
    max_messages = config["LESSON_MAX_MESSAGES"]
    if sent >= max_messages and extra_turn is None:
        raise ConversationFull(
            "CONVERSATION_FULL",
            f"You've sent {name} {max_messages} messages about {concept.title} in this session. "
            "Move on to the next concept, or finish the session!",
        )
    check_can_teach(teaching_session, concept, name, config)

    checked = check_explanation(
        explanation,
        concept.content,
        config,
        reply=bool(earlier) or extra_turn is not None,
        names=concept_names(concept),
    )
    turns = [(attempt.explanation, attempt.lino_reaction) for attempt in earlier]
    heard = listen_to_explanation(
        services.listener,
        concept,
        checked.text,
        earlier_turns=turns + ([extra_turn] if extra_turn else []),
        last=sent + 1 >= max_messages or extra_turn is not None,
        earlier_topics=latest_teach_needs(earlier).get("topics", {}) if sent else None,
        earlier_wrong_ideas=still_believed(attempt.needs for attempt in earlier),
        notes_checked_before=[
            quote for attempt in earlier for quote in attempt.needs.get("notes_checked", [])
        ],
    )

    attempt = TeachingAttempt(
        teaching_session=teaching_session,
        concept=concept,
        lesson_type=TEACH_LINO,
        explanation=checked.text,
        lino_reaction=heard.reaction,
        needs=heard.needs,
        simplicity=heard.simplicity,
    )
    db.session.add(attempt)
    db.session.commit()
    return attempt


def check_can_teach(teaching_session, concept, name, config):
    """Raise SessionFinished, SessionFull (a new concept in a full session), or NotInPool."""
    if teaching_session.is_finished:
        raise SessionFinished(
            "SESSION_FINISHED",
            f"This session is already finished. Start a new session to keep teaching {name}.",
        )
    taught = {attempt.concept_id for attempt in teaching_session.attempts}
    limit = config["SESSION_MAX_LESSONS"]
    if concept.id not in taught and len(taught) >= limit:
        raise SessionFull(
            "SESSION_FULL",
            f"This session already has {limit} concepts. Finish it to see how {name} does!",
        )
    # All teaching happens in the Active Pool (DEC-029, "simpler Library and Active Pool")
    if not is_active(concept, pool_module_ids(teaching_session.user_id)):
        raise NotInPool(
            "NOT_IN_POOL",
            f"{name} can only learn concepts from Studying Now. Add this module (with the "
            "concept ticked) to Studying Now to teach it.",
        )


def ask_knowledge_check(teaching_session, concept, question, services, config):
    """The session's Knowledge Check question (DEC-031 item 3): Lino answers from what he was
    taught. Returns the saved knowledge_check dict. See bybe/lessons/knowledge_check.py."""
    name = duck_name(teaching_session)
    check_open(teaching_session, name)
    return ask_lino(teaching_session, concept, question, services.checker, config, name)


def reply_to_knowledge_check(teaching_session, explanation, services, config):
    """The student's one reply to Lino's Knowledge Check answer: a Teach Lino message about that
    concept, which counts for seatwork. Returns the saved TeachingAttempt."""
    name = duck_name(teaching_session)
    check_open(teaching_session, name)
    check = check_to_reply_to(teaching_session, name)
    concept = db.session.get(Concept, check["concept_id"])
    attempt = teach_lesson(
        teaching_session,
        concept,
        explanation,
        services,
        config,
        extra_turn=(check["question"], check["lino_answer"]),
    )
    save_reply(teaching_session, attempt)
    return attempt


def check_open(teaching_session, name):
    if teaching_session.is_finished:
        raise SessionFinished(
            "SESSION_FINISHED",
            f"This session is already finished. Start a new session to keep teaching {name}.",
        )


def craft_analogy(teaching_session, concept, analogy, explanation, services, config):
    """Analogy Craft, a detour inside the Teach Lino chat (DEC-042 item 4, DEC-043): the student
    compares the concept with something familiar (`analogy`, the name on the ticket) and says how
    they work the same way; Lino lines up the matching parts, and asks one clarification only when
    part of it is vague or misleading. The answer to that clarification is the second (and last)
    message; the name is kept from the first. Returns the saved TeachingAttempt ("analogy").

    Raises NoFollowUp when Lino isn't leading the student into Analogy Craft now, LessonError
    (NO_ANALOGY), and the same errors as teach_lesson.
    """
    name = duck_name(teaching_session)
    check_can_teach(teaching_session, concept, name, config)
    detour = detour_for(teaching_session, concept, config)
    if detour is None or detour["kind"] != "analogy":
        raise NoFollowUp(
            "NO_FOLLOW_UP",
            f"{name} isn't asking for an analogy about {concept.title} right now. "
            "Keep teaching him in the chat!",
        )

    attempts = earlier_messages(teaching_session, concept)
    started = detours_in(attempts)[-1][2] if detour["started"] else []
    if started:
        analogy = started[0].needs["analogy"]
        earlier = (started[0].explanation, started[-1].lino_reaction)
    else:
        if not isinstance(analogy, str) or not analogy.strip():
            raise LessonError("NO_ANALOGY", f"Write what {concept.title} works like.")
        analogy = check_analogy_name(analogy, config)
        earlier = None
    checked = check_explanation(
        explanation,
        concept.content,
        config,
        reply=True,
        max_words=config["ANALOGY_MAX_WORDS"],
        names=concept_names(concept),
    )
    heard = read_analogy(
        services.analogy_reader,
        concept,
        analogy,
        checked.text,
        earlier=earlier,
        last=len(started) + 1 >= config["ANALOGY_MAX_MESSAGES"],
    )
    return save_detour_message(teaching_session, concept, "analogy", checked.text, heard, detour)


def bust_jargon(teaching_session, concept, explanation, services, config):
    """Jargon Buster, a detour inside the Teach Lino chat (DEC-042 item 4, DEC-043): the student
    explains the word Lino tripped over, in a sentence or two. Returns the saved TeachingAttempt
    (lesson type "jargon").

    The word is the one code chose (detours.detour_for), never one sent by the browser.
    Everything the student explains counts as teaching for seatwork (DEC-042 item 5).
    Raises NoFollowUp when Lino isn't leading the student into Jargon Buster now, and the same
    errors as teach_lesson.
    """
    name = duck_name(teaching_session)
    check_can_teach(teaching_session, concept, name, config)
    detour = detour_for(teaching_session, concept, config)
    if detour is None or detour["kind"] != "jargon":
        raise NoFollowUp(
            "NO_FOLLOW_UP",
            f"{name} isn't stuck on a word in {concept.title} right now. "
            "Keep teaching him in the chat!",
        )

    checked = check_explanation(
        explanation,
        concept.content,
        config,
        reply=True,
        max_words=config["JARGON_MAX_WORDS"],
        names=concept_names(concept),
    )
    heard = listen_to_jargon(services.jargon_buster, concept, detour["term"], checked.text)
    return save_detour_message(teaching_session, concept, "jargon", checked.text, heard, detour)


def save_detour_message(teaching_session, concept, kind, text, heard, detour):
    """Save a detour's message. Its first message keeps the line Lino started the detour with, so
    the chat shows it again when the page is opened again."""
    needs = dict(heard.needs)
    if not detour["started"]:
        needs["lead"] = detour["line"]
    attempt = TeachingAttempt(
        teaching_session=teaching_session,
        concept=concept,
        lesson_type=kind,
        explanation=text,
        lino_reaction=heard.reaction,
        needs=needs,
        simplicity=None,
    )
    db.session.add(attempt)
    db.session.commit()
    return attempt


def skip_detour(teaching_session, concept, config):
    """"Skip this" (DEC-043 item 3): back to the chat without answering the detour Lino started.
    The skip is kept on the message after which Lino chose the detour, so the chat goes on and
    the same detour isn't chosen again; a skipped word stays in Lino's memory.

    Raises SessionFinished, or NoFollowUp when there is no detour to skip.
    """
    name = duck_name(teaching_session)
    check_open(teaching_session, name)
    detour = detour_for(teaching_session, concept, config)
    if detour is None:
        raise NoFollowUp("NO_FOLLOW_UP", f"{name} isn't waiting for anything here.")
    if detour["started"] and detour["kind"] == "tries_it":  # the try itself is skipped
        concept_history(teaching_session, concept)[-1].lino_try.skipped = True
        db.session.commit()
        return
    last = earlier_messages(teaching_session, concept)[-1]
    line = detour["line"]
    if detour["started"]:  # the detour's own lead line, from its first message
        line = detours_in(earlier_messages(teaching_session, concept))[-1][2][0].needs.get("lead", "")
    needs = {key: value for key, value in last.needs.items() if key != "dev_detour"}
    last.needs = {
        **needs,
        "skipped": {"kind": detour["kind"], "term": detour["term"], "line": line},
    }
    db.session.commit()


DEV_FORMATS = ("table", "code", "flowchart")


def force_detour(teaching_session, concept, kind, term, format_, config):
    """Dev options (/devoptions, only in debug mode; the route checks): start a detour on this
    concept now, whatever Lino's state and the limits. It is marked on the latest message and
    chosen by detours.forced_detour until something new happens. Returns the detour.

    Raises SessionFinished, or LessonError (NO_MESSAGES before any message about the concept,
    BAD_DETOUR for an unknown kind, a Jargon Buster without a word, or an unknown format).
    """
    name = duck_name(teaching_session)
    check_open(teaching_session, name)
    messages = earlier_messages(teaching_session, concept)
    if not messages:
        raise LessonError("NO_MESSAGES", f"Send {name} one message about this concept first.")
    term = term.strip() if isinstance(term, str) else ""
    if kind not in BUILT_DETOURS or (kind == "jargon" and not 0 < len(term) <= 40):
        raise LessonError("BAD_DETOUR", "Choose a detour (and a word for Jargon Buster).")
    if format_ not in (None, "", *DEV_FORMATS):
        raise LessonError("BAD_DETOUR", "Choose table, code, or flowchart.")
    last = messages[-1]
    needs = {key: value for key, value in last.needs.items() if key != "skipped"}
    last.needs = {
        **needs,
        "dev_detour": {
            "kind": kind,
            "term": term if kind == "jargon" else None,
            "format": format_ or None,
            "steps": len(concept_history(teaching_session, concept)),
        },
    }
    db.session.commit()
    return detour_for(teaching_session, concept, config)


def start_lino_try(teaching_session, concept, services, config):
    """Lino Tries It (DEC-042 item 4, DEC-043): Lino writes his attempt at the concept, from what
    the student taught him about it in this session. Returns the saved LinoTry (fits False when
    no table, code, or flowchart suits the concept: the detour then ends).

    Raises NoFollowUp when Lino isn't leading the student into Lino Tries It now (or it already
    started), and AIServiceUnavailable (nothing saved).
    """
    name = duck_name(teaching_session)
    check_can_teach(teaching_session, concept, name, config)
    detour = detour_for(teaching_session, concept, config)
    if detour is None or detour["kind"] != "tries_it" or detour["started"]:
        raise NoFollowUp("NO_FOLLOW_UP", f"{name} isn't trying {concept.title} himself right now.")
    taught = [attempt.explanation for attempt in earlier_messages(teaching_session, concept)]
    return start_try(
        teaching_session, concept, services.trier, taught, detour["line"], detour.get("format")
    )


def pick_mistake(teaching_session, lino_try, choice):
    """The student picks the part they think is Lino's mistake. Returns True if right.

    Raises SessionFinished, or NoFollowUp when the try is already solved, skipped, or doesn't fit,
    and LessonError (BAD_PICK) for a pick that isn't one of the parts.
    """
    name = duck_name(teaching_session)
    check_open(teaching_session, name)
    if not lino_try.fits or lino_try.solved or lino_try.skipped:
        raise NoFollowUp("NO_FOLLOW_UP", f"{name} isn't waiting for you to spot a mistake here.")
    parts = len(choices_of(lino_try.content))
    if not isinstance(choice, int) or isinstance(choice, bool) or not 0 <= choice < parts:
        raise LessonError("BAD_PICK", "Pick one of the parts of Lino's attempt.")
    return pick(lino_try, choice)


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
