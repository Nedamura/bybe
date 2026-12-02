"""Analogy Craft (DEC-042 item 4): when Lino wants more clarification, the student compares the
concept with something familiar (the student makes the analogy, DEC-027 item 4), and code checks
what Gemini says Lino took from it.

Rejections (nothing is saved): not in English (NOT_ENGLISH), not a comparison (OFF_TOPIC), and the
analogy's name too long or with words not allowed (free checks, no request).

Checks on Gemini's answer:
- a matching pair counts only if its student quote is found in what the student wrote for this
  analogy (each piece, when Gemini joins two places with "..."), and both parts are short (at
  most 8 words); at most 4 pairs, no repeats
- a wrong idea counts only if both quotes are found and it could be false (as for Teach Lino);
  otherwise it is "unsure"
- Lino asks a clarification only when Gemini names an unclear part or code verified a wrong idea,
  and never on the last message (ANALOGY_MAX_MESSAGES); otherwise the analogy is done. When he
  must ask but Gemini's reply has no question (going along with a wrong idea, say), a fixed
  puzzled line is used, quoting the student's own words
"""

import re
from dataclasses import dataclass

from bybe.ai.exceptions import AIServiceUnavailable
from bybe.lessons.exceptions import ExplanationRejected
from bybe.lessons.free_checks import check_allowed_words, check_length, sanitize
from bybe.lessons.listening import sort_wrong_ideas, terms_in
from bybe.lessons.quotes import quote_found

MAX_PAIRS = 4
MAX_PART_WORDS = 8
NAME_MAX_CHARACTERS = 40
DONE_LINE = "Ohh, I can picture it now!"
UNCLEAR_LINE = "Hmm, I can't quite picture that part yet. Can you tell me more about it?"
QUOTE_GAP = re.compile(r"\s*(?:\.\.\.|…)\s*")  # Gemini joins two places with "..."


@dataclass
class AnalogyHeard:
    """What Lino took from an Analogy Craft message."""

    reaction: str
    needs: dict  # analogy, pairs, unclear_part, needs_clarification, done, wrong_ideas, unsure_ideas


def check_analogy_name(name, config):
    """The free checks on what the concept is compared with ("Student ID"). Returns it tidied."""
    text = sanitize(name)
    check_length(text, 1, config["ANALOGY_NAME_MAX_WORDS"])
    if len(text) > NAME_MAX_CHARACTERS:
        raise ExplanationRejected(
            "NAME_TOO_LONG", "Keep the name of your analogy short, like \"Student ID\"."
        )
    check_allowed_words(text)
    return text


def read_analogy(reader, concept, analogy, explanation, earlier=None, last=False):
    """Let Lino read an Analogy Craft message. Returns AnalogyHeard.

    analogy: what the concept is compared with (already checked); explanation: the student's
    message (already through the free checks); earlier: (the first explanation, Lino's question)
    for the answer to his clarification; last: True when no more messages are allowed.
    Raises ExplanationRejected (NOT_ENGLISH, OFF_TOPIC) or AIServiceUnavailable.
    """
    answer = reader.read(concept.title, concept.content, analogy, explanation, earlier, last)
    if not answer.in_english:
        raise ExplanationRejected("NOT_ENGLISH", "Please explain it in English.")
    if not answer.on_topic:
        raise ExplanationRejected(
            "OFF_TOPIC",
            f'This doesn\'t seem to compare "{concept.title}" with "{analogy}". '
            "Say how the two work the same way.",
        )
    reaction = answer.lino_reaction.strip()
    if not reaction:
        raise AIServiceUnavailable("Gemini gave Lino an empty reaction.")

    written = explanation if not earlier else f"{earlier[0]} {explanation}"
    pairs = checked_pairs(answer.pairs, written)
    wrong_ideas, unsure_ideas = sort_wrong_ideas(answer.wrong_ideas, explanation, concept.content)
    unclear = " ".join(answer.unclear_part.split())
    needs_clarification = bool(unclear or wrong_ideas) and not last
    if not needs_clarification and "?" in reaction:
        reaction = DONE_LINE  # he asks nothing once the analogy is done
    if needs_clarification and "?" not in reaction:
        reaction = puzzled_line(wrong_ideas)  # he never goes along with a wrong idea
    return AnalogyHeard(
        reaction=reaction,
        needs={
            "analogy": analogy,
            "pairs": pairs,
            "unclear_part": unclear if needs_clarification else "",
            "needs_clarification": needs_clarification,
            "done": not needs_clarification,
            "wrong_ideas": wrong_ideas,
            "unsure_ideas": unsure_ideas,
            # words he didn't understand, which can lead into Jargon Buster (DEC-043)
            "unexplained_terms": terms_in(answer.unexplained_terms, explanation),
        },
    )


def puzzled_line(wrong_ideas):
    """Lino's question when he must ask about the analogy: about the student's own words of a
    wrong idea, or about the unclear part in general."""
    if wrong_ideas:
        quote = " ".join(wrong_ideas[0]["student_quote"].split()).rstrip(".")
        return f'Hmm, wait. You said "{quote}"... how would that work?'
    return UNCLEAR_LINE


def found_in(quote, written):
    """True if every piece of the quote (pieces joined by "...") is in what the student wrote."""
    pieces = [piece for piece in QUOTE_GAP.split(quote) if piece.strip()]
    return bool(pieces) and all(quote_found(piece, written) for piece in pieces)


def checked_pairs(pairs, written):
    """The matching pairs whose quote is in what the student wrote, with short parts, at most 4,
    without repeats, as plain dicts."""
    kept, seen = [], set()
    for pair in pairs:
        concept_part = " ".join(pair.concept_part.split())
        analogy_part = " ".join(pair.analogy_part.split())
        if not concept_part or not analogy_part:
            continue
        if max(len(concept_part.split()), len(analogy_part.split())) > MAX_PART_WORDS:
            continue
        if not found_in(pair.student_quote, written):
            continue
        key = (concept_part.casefold(), analogy_part.casefold())
        if key in seen:
            continue
        seen.add(key)
        kept.append({"concept_part": concept_part, "analogy_part": analogy_part})
    return kept[:MAX_PAIRS]
