"""Lino's opening questions when a session starts (DEC-040).

The session builder gives each lesson a fixed line ("Ooh, Stacks! Can you teach me that one?").
When a session is started, one Gemini request replaces those lines with questions that fit what
each concept is about and point at one of its topics. Gemini only sees what Lino may know:
- a new concept: its title, its module, and its topics (the names shown in the topic guide);
- a concept he learned before: also what the student taught him the last time it was graded,
  and any wrong idea he still believes.
It never sees the notes. If Gemini can't help, or a question isn't usable, the fixed line stays:
starting a session never fails because of this.
"""

import logging

from bybe.ai.exceptions import AIServiceUnavailable
from bybe.ai.gemini_opener import LessonToOpen
from bybe.extensions import db
from bybe.models import Concept, ConceptProgress, TeachingAttempt, TeachingSession

logger = logging.getLogger(__name__)

MAX_QUESTION_WORDS = 40  # the prompt asks for at most 30; a little room before it is refused
REMEMBERED_MESSAGES = 4  # the student's last messages about a concept that Lino recalls


def add_opening_questions(plan, user_id, opener):
    """Put Lino's opening question into each lesson's "lino_line" of a plan about to be saved.
    opener: a GeminiOpener, or None (then the fixed lines stay). Returns the plan."""
    lessons = plan.get("lessons") or []
    if opener is None or not lessons:
        return plan

    to_open = [
        lesson_to_open(str(number), lesson, user_id)
        for number, lesson in enumerate(lessons, start=1)
    ]
    try:
        answer = opener.open(to_open)
    except AIServiceUnavailable as problem:
        logger.warning("Lino's opening questions fell back to the fixed lines: %s", problem)
        return plan

    written = {item.lesson_id.strip(): item.question for item in answer.openers}
    for number, lesson in enumerate(lessons, start=1):
        question = usable(written.get(str(number), ""))
        if question:
            lesson["lino_line"] = question
    return plan


def lesson_kind(lesson):
    """ "wrong_idea" for a lesson tagged Needs fixing, otherwise its reason: "new", "review", or
    "practice"."""
    return "wrong_idea" if lesson.get("needs_fixing") else lesson.get("reason", "new")


def lesson_to_open(lesson_id, lesson, user_id):
    """What Gemini may see about one planned lesson: never the notes."""
    kind = lesson_kind(lesson)
    concept = db.session.get(Concept, lesson["concept_id"])
    remembers, believes = [], []
    if kind != "new":
        remembers = remembered_explanations(user_id, lesson["concept_id"])
        believes = believed_wrong_ideas(user_id, lesson["concept_id"])
    return LessonToOpen(
        lesson_id=lesson_id,
        kind=kind,
        title=concept.title if concept else lesson.get("concept_title", ""),
        module_title=lesson.get("module_title", ""),
        topics=list(lesson.get("key_terms") or []),
        remembers=remembers,
        believes=believes,
    )


def remembered_explanations(user_id, concept_id):
    """What the student taught Lino about a concept the last time it was graded: their messages
    in the latest finished session that taught it (at most the last REMEMBERED_MESSAGES)."""
    latest_session = db.session.scalar(
        db.select(TeachingAttempt.teaching_session_id)
        .join(TeachingSession)
        .where(
            TeachingSession.user_id == user_id,
            TeachingSession.finished_at.is_not(None),
            TeachingAttempt.concept_id == concept_id,
        )
        .order_by(TeachingAttempt.id.desc())
        .limit(1)
    )
    if latest_session is None:
        return []
    attempts = db.session.scalars(
        db.select(TeachingAttempt)
        .where(
            TeachingAttempt.teaching_session_id == latest_session,
            TeachingAttempt.concept_id == concept_id,
        )
        .order_by(TeachingAttempt.id)
    )
    return [attempt.explanation for attempt in attempts][-REMEMBERED_MESSAGES:]


def believed_wrong_ideas(user_id, concept_id):
    """The wrong ideas about a concept that Lino still believes (his memory's open needs)."""
    memory = db.session.scalar(
        db.select(ConceptProgress).where(
            ConceptProgress.user_id == user_id, ConceptProgress.concept_id == concept_id
        )
    )
    if memory is None:
        return []
    return [
        idea["student_quote"]
        for idea in (memory.open_needs or {}).get("wrong_ideas", [])
        if idea.get("student_quote")
    ]


def usable(question):
    """Gemini's question on one line, or None if it can't be used: empty, not a question, too
    long, or holding something that looks like a tag."""
    text = " ".join((question or "").split())
    if not text or "?" not in text or "<" in text or len(text.split()) > MAX_QUESTION_WORDS:
        return None
    return text
