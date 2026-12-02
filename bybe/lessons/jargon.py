"""Jargon Buster (DEC-042 item 4): the student explains one word Lino didn't understand, in a
sentence or two, and code checks what Gemini says Lino took from it.

Rejections (nothing is saved): not in English (NOT_ENGLISH), not about the word (OFF_TOPIC).

Checks on Gemini's answer, as for Teach Lino (bybe/lessons/listening.py):
- a wrong idea counts only if both quotes are found and it could be a false statement;
  otherwise it is kept as "unsure" and never called wrong
- Lino understands the word (the card splits) only if Gemini says the explanation says what the
  word is or does, there is no verified wrong idea, and "What Lino understood" is a usable
  sentence: not empty, no question, at most 40 words
"""

from dataclasses import dataclass

from bybe.ai.exceptions import AIServiceUnavailable
from bybe.lessons.exceptions import ExplanationRejected
from bybe.lessons.listening import sort_wrong_ideas, terms_in

MAX_UNDERSTOOD_WORDS = 40


@dataclass
class JargonHeard:
    """What Lino took from a Jargon Buster explanation."""

    reaction: str
    needs: dict  # term, understood, what_lino_understood, wrong_ideas, unsure_ideas


def listen_to_jargon(buster, concept, term, explanation):
    """Let Lino read the student's explanation of a word. Returns JargonHeard.

    explanation must already have passed the free checks. Raises ExplanationRejected if it is not
    in English or not about the word, and AIServiceUnavailable if Gemini can't read it.
    """
    answer = buster.bust(concept.title, concept.content, term, explanation)
    if not answer.in_english:
        raise ExplanationRejected("NOT_ENGLISH", "Please explain it in English.")
    if not answer.on_topic:
        raise ExplanationRejected(
            "OFF_TOPIC", f'This doesn\'t seem to be about "{term}". Try explaining what it means.'
        )

    reaction = answer.lino_reaction.strip()
    if not reaction:
        raise AIServiceUnavailable("Gemini gave Lino an empty reaction.")

    wrong_ideas, unsure_ideas = sort_wrong_ideas(answer.wrong_ideas, explanation, concept.content)
    understood_line = usable_understood(answer.what_lino_understood)
    understood = answer.explains_term and not wrong_ideas and bool(understood_line)
    return JargonHeard(
        reaction=reaction,
        needs={
            "term": term,
            "understood": understood,
            "what_lino_understood": understood_line if understood else "",
            "wrong_ideas": wrong_ideas,
            "unsure_ideas": unsure_ideas,
            # other words he didn't understand, for the next detour (DEC-043)
            "unexplained_terms": [
                word for word in terms_in(answer.unexplained_terms, explanation)
                if word.casefold() != term.casefold()
            ],
        },
    )


def usable_understood(text):
    """Gemini's "What Lino understood" sentence, or "" if it can't be shown: empty, a question,
    or too long to be one plain sentence."""
    text = " ".join(text.split())
    if not text or "?" in text or len(text.split()) > MAX_UNDERSTOOD_WORDS:
        return ""
    return text
