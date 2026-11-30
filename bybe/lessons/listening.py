"""Lino listens to an explanation, and code checks what Gemini says he heard (DEC-026, DEC-028).

Rejections (nothing is saved):
- not in English  -> NOT_ENGLISH
- not on topic    -> OFF_TOPIC (Tier 2)

Checks on Gemini's answer:
- a wrong idea counts only if its student quote is found in the explanation AND its notes quote
  is found in the concept's text; otherwise it is kept as "unsure" and never called wrong
- an unexplained term must appear in the explanation
- simplicity is limited to 0-1, and the lists are capped
- an empty reaction means Gemini gave no usable answer
"""

from dataclasses import dataclass

from bybe.ai.exceptions import AIServiceUnavailable
from bybe.lessons.exceptions import ExplanationRejected
from bybe.lessons.quotes import quote_found

MAX_MISSING_POINTS = 4
MAX_UNEXPLAINED_TERMS = 5


@dataclass
class LinoHeard:
    """What Lino took from one explanation: his reaction and what he still needs."""

    reaction: str
    needs: dict  # wrong_ideas, unsure_ideas, missing_points, unexplained_terms
    simplicity: float  # a note for the student only, never used for rewards


def listen_to_explanation(listener, concept, explanation, earlier_turns=(), last=False):
    """Let Lino listen to an explanation of a concept. Returns LinoHeard.

    explanation must already have passed the free checks. In a Teach Lino conversation it is the
    student's newest message, and earlier_turns are the (student message, Lino's reply) pairs
    before it, oldest first; last is True when no more messages about it are allowed (DEC-033).
    Wrong ideas and unexplained terms are still checked against the newest message only.
    Raises ExplanationRejected if it is not in English or not on topic, and AIServiceUnavailable
    if Gemini can't listen.
    """
    answer = listener.listen(concept.title, concept.content, explanation, earlier_turns, last)

    if not answer.in_english:
        raise ExplanationRejected("NOT_ENGLISH", "Please explain it in English.")
    if not answer.on_topic:
        raise ExplanationRejected(
            "OFF_TOPIC",
            f'This doesn\'t seem to be about "{concept.title}". '
            f'Try explaining "{concept.title}" in your own words.',
        )

    reaction = answer.lino_reaction.strip()
    if not reaction:
        raise AIServiceUnavailable("Gemini gave Lino an empty reaction.")

    wrong_ideas, unsure_ideas = sort_wrong_ideas(answer.wrong_ideas, explanation, concept.content)
    needs = {
        "wrong_ideas": wrong_ideas,
        "unsure_ideas": unsure_ideas,
        "missing_points": clean_list(answer.missing_points)[:MAX_MISSING_POINTS],
        "unexplained_terms": terms_in(answer.unexplained_terms, explanation),
    }
    return LinoHeard(reaction=reaction, needs=needs, simplicity=between_0_and_1(answer.simplicity))


def sort_wrong_ideas(wrong_ideas, explanation, concept_text):
    """Split Gemini's wrong ideas into verified ones and unsure ones, as plain dicts."""
    verified, unsure = [], []
    for idea in wrong_ideas:
        quotes = {
            "student_quote": idea.student_quote.strip(),
            "notes_quote": idea.notes_quote.strip(),
        }
        said_by_student = quote_found(idea.student_quote, explanation)
        contradicted_by_notes = quote_found(idea.notes_quote, concept_text)
        if said_by_student and contradicted_by_notes:
            verified.append(quotes)
        else:
            unsure.append(quotes)
    return verified, unsure


def clean_list(items):
    """The items with spaces trimmed, without empty ones."""
    return [item.strip() for item in items if item.strip()]


def terms_in(terms, explanation):
    """The terms that really appear in the explanation, without repeats, at most 5."""
    kept, seen = [], set()
    for term in clean_list(terms):
        key = term.lower()
        if key not in seen and quote_found(term, explanation):
            kept.append(term)
            seen.add(key)
    return kept[:MAX_UNEXPLAINED_TERMS]


def between_0_and_1(number):
    return min(max(number, 0.0), 1.0)
