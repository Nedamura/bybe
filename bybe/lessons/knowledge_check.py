"""Knowledge Check (DEC-031 item 3, DEC-042): once per session, just before seatwork, the student
asks Lino one question about a concept taught in the session, reads his answer, and may reply once
to fix it. Optional, and never graded or rewarded.

- The question is not teaching: it is kept on the session (TeachingSession.knowledge_check), never
  as a lesson, so a question that contains its own answer can't raise Lino's seatwork score.
- Lino answers only from what the student taught him in this session (seatwork's honesty rules,
  DEC-026 item 4): Gemini quotes the student's messages, code checks that the quotes are there,
  and without a quote found Lino says he wasn't taught that.
- The reply is teaching: one extra Teach Lino message about the concept (beyond the message limit),
  which Lino hears after the question and his answer, and which counts for seatwork.

Rejections (nothing is saved): too short or too long, words not allowed (free checks, no request);
not in English or not about the concept (after the request).
"""

from bybe.ai.exceptions import AIServiceUnavailable
from bybe.extensions import db
from bybe.lessons.exceptions import ExplanationRejected, LessonError
from bybe.lessons.free_checks import check_allowed_words, check_length, sanitize
from bybe.lessons.quotes import quote_found

MAX_QUOTES = 3
NOT_TAUGHT_ANSWER = "Hmm, you didn't teach me about that yet, so I don't know!"


class CheckNotAllowed(LessonError):
    """The Knowledge Check can't be used now: already used, not asked yet, or already replied to."""


def check_question(question, config):
    """The free checks on a question: its length and its words. Returns the tidied question."""
    text = sanitize(question)
    check_length(text, config["CHECK_MIN_WORDS"], config["CHECK_MAX_WORDS"])
    check_allowed_words(text)
    return text


def taught_in_session(teaching_session):
    """(concept title, the student's message) for every lesson message of the session, oldest
    first: everything Lino learned in it (DEC-039 counts the whole session)."""
    return [(attempt.concept.title, attempt.explanation) for attempt in teaching_session.attempts]


def ask_lino(teaching_session, concept, question, checker, config, name="Lino"):
    """Ask Lino the session's one question about a concept taught in it. Returns the saved
    knowledge_check dict. The caller checks the session is open.

    Raises CheckNotAllowed (CHECK_USED, NOT_TAUGHT_HERE), ExplanationRejected, or
    AIServiceUnavailable (nothing saved; the student can ask again).
    """
    if teaching_session.knowledge_check:
        raise CheckNotAllowed(
            "CHECK_USED", f"You've already asked {name} your question in this session."
        )
    if concept.id not in {attempt.concept_id for attempt in teaching_session.attempts}:
        raise CheckNotAllowed(
            "NOT_TAUGHT_HERE", f"Ask {name} about a concept you taught in this session."
        )

    text = check_question(question, config)
    taught = taught_in_session(teaching_session)
    answer = checker.answer(concept.title, text, taught)
    if not answer.in_english:
        raise ExplanationRejected("NOT_ENGLISH", "Please ask your question in English.")
    if not answer.on_topic:
        raise ExplanationRejected(
            "OFF_TOPIC",
            f'This doesn\'t seem to be about "{concept.title}". '
            f"Ask {name} about something you taught him.",
        )
    lino_answer = " ".join(answer.lino_answer.split())
    if not lino_answer:
        raise AIServiceUnavailable("Gemini gave Lino an empty answer.")

    teaching = " ".join(explanation for _, explanation in taught)
    quotes = [q.strip() for q in answer.quotes if q.strip() and quote_found(q, teaching)]
    quotes = quotes[:MAX_QUOTES]
    if not quotes:  # nothing he was taught backs the answer: he says so (honesty rule)
        lino_answer = NOT_TAUGHT_ANSWER

    teaching_session.knowledge_check = {
        "concept_id": concept.id,
        "concept_title": concept.title,
        "question": text,
        "lino_answer": lino_answer,
        "quotes": quotes,
        "taught": bool(quotes),
        "reply_id": None,
    }
    db.session.commit()
    return teaching_session.knowledge_check


def check_to_reply_to(teaching_session, name="Lino"):
    """The session's Knowledge Check, if the student can still reply to Lino's answer.

    Raises CheckNotAllowed (NO_CHECK, REPLY_USED).
    """
    check = teaching_session.knowledge_check
    if not check:
        raise CheckNotAllowed("NO_CHECK", f"Ask {name} your question first.")
    if check.get("reply_id"):
        raise CheckNotAllowed("REPLY_USED", f"You've already replied to {name}'s answer.")
    return check


def save_reply(teaching_session, attempt):
    """Remember that the Knowledge Check was replied to (a new dict, so the change is saved)."""
    teaching_session.knowledge_check = {**teaching_session.knowledge_check, "reply_id": attempt.id}
    db.session.commit()
