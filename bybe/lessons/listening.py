"""Lino listens to an explanation, and code checks what Gemini says he heard (DEC-026, DEC-028).

Rejections (nothing is saved):
- not in English  -> NOT_ENGLISH
- not on topic    -> OFF_TOPIC (Tier 2)

Checks on Gemini's answer:
- a wrong idea counts only if its student quote is found in the explanation AND its notes quote
  is found in the concept's text AND the student quote could be a false statement (not a lone
  word, and not a list compared with a list); otherwise it is kept as "unsure" and never
  called wrong
- an unexplained term must appear in the explanation
- simplicity is limited to 0-1, and the lists are capped
- an empty reaction means Gemini gave no usable answer
- Lino gets it (code decides, DEC-035 amendment): every one of the concept's topics is
  explained and the message has no verified wrong idea (for a concept without topics: no
  verified wrong idea and no missing points). Then his question-free reply is used, or a
  fixed line if Gemini's has a question or is empty
"""

import re
from dataclasses import dataclass

from bybe.ai.exceptions import AIServiceUnavailable
from bybe.lessons.exceptions import ExplanationRejected
from bybe.lessons.quotes import quote_found

MAX_MISSING_POINTS = 4
MAX_UNEXPLAINED_TERMS = 5
MIN_WRONG_IDEA_WORDS = 3  # a lone word or item ("DNS") is not a statement that can be false
LIST_SEPARATORS = re.compile(r",|;|\band\b|\bor\b", re.IGNORECASE)


@dataclass
class LinoHeard:
    """What Lino took from one explanation: his reaction and what he still needs."""

    reaction: str
    needs: dict  # wrong_ideas, unsure_ideas, missing_points, unexplained_terms, topics,
    #              lino_gets_it
    simplicity: float  # a note for the student only, never used for rewards


def listen_to_explanation(
    listener, concept, explanation, earlier_turns=(), last=False, earlier_topics=None
):
    """Let Lino listen to an explanation of a concept. Returns LinoHeard.

    explanation must already have passed the free checks. In a Teach Lino conversation it is the
    student's newest message, and earlier_turns are the (student message, Lino's reply) pairs
    before it, oldest first; last is True when no more messages about it are allowed (DEC-033).
    Wrong ideas and unexplained terms are still checked against the newest message only.
    earlier_topics: the topic guide after the previous message ({topic: state}), so a topic
    never goes back to a lower state in a session (DEC-035).
    Raises ExplanationRejected if it is not in English or not on topic, and AIServiceUnavailable
    if Gemini can't listen.
    """
    topics = list(getattr(concept, "key_terms", None) or [])
    answer = listener.listen(
        concept.title, concept.content, explanation, earlier_turns, last, tuple(topics)
    )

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
        "topics": topic_guide(topics, answer.topics, earlier_topics or {}, wrong_ideas),
    }
    needs["lino_gets_it"] = lino_gets_it(needs, has_topics=bool(topics))
    if needs["lino_gets_it"]:
        reaction = got_it_reaction(answer.lino_got_it_reaction)
    return LinoHeard(reaction=reaction, needs=needs, simplicity=between_0_and_1(answer.simplicity))


GOT_IT_LINE = "Ohhh, I get it now! Thank you for teaching me."


def lino_gets_it(needs, has_topics):
    """True if Lino understands the concept after this message (DEC-035 amendment): no verified
    wrong idea, and every topic explained (or, for a concept without topics, no missing points).
    Decided by code from the checked needs, never by Gemini saying so; rewards never depend on it.
    """
    if needs["wrong_ideas"]:
        return False
    if has_topics:
        return all(state == "explained" for state in needs["topics"].values())
    return not needs["missing_points"]


def got_it_reaction(text):
    """Lino's reply when he gets it: Gemini's question-free reply, or a fixed line if it is
    empty or still asks something."""
    text = text.strip()
    if not text or "?" in text:
        return GOT_IT_LINE
    return text


TOPIC_STATES = ("not_yet", "mentioned", "explained")  # in order: a topic only moves forward


def topic_guide(topics, answered, earlier, wrong_ideas=()):
    """The topic guide after this message: {topic: state} for each of the concept's topics.

    Only the concept's own topics count (Gemini's names are matched to them, ignoring case), a
    topic Gemini doesn't mention keeps its earlier state, and no topic goes back to a lower
    state within a session (DEC-035). A topic named in a wrong idea of this message rises at
    most to "mentioned": explaining it wrongly is not explaining it.
    """
    by_name = {topic.casefold(): topic for topic in topics}
    guide = {topic: earlier.get(topic, "not_yet") for topic in topics}
    in_wrong_ideas = " ".join(
        f"{idea['student_quote']} {idea['notes_quote']}" for idea in wrong_ideas
    ).casefold()
    for item in answered:
        topic = by_name.get(item.topic.strip().casefold())
        if topic is None or item.state not in TOPIC_STATES:
            continue
        state = item.state
        if state == "explained" and topic.casefold() in in_wrong_ideas:
            state = "mentioned"
        if TOPIC_STATES.index(state) > TOPIC_STATES.index(guide[topic]):
            guide[topic] = state
    return guide


def sort_wrong_ideas(wrong_ideas, explanation, concept_text):
    """Split Gemini's wrong ideas into verified ones and unsure ones, as plain dicts."""
    verified, unsure = [], []
    for idea in wrong_ideas:
        # An incomplete answer, or one with something extra, is never a wrong idea (DEC-035):
        # it is dropped here (what was left out is already among the missing points)
        if idea.kind != "false":
            continue
        quotes = {
            "student_quote": idea.student_quote.strip(),
            "notes_quote": idea.notes_quote.strip(),
        }
        said_by_student = quote_found(idea.student_quote, explanation)
        contradicted_by_notes = quote_found(idea.notes_quote, concept_text)
        if said_by_student and contradicted_by_notes and could_be_false(idea):
            verified.append(quotes)
        else:
            unsure.append(quotes)
    return verified, unsure


def could_be_false(idea):
    """False if the student quote can't be a false statement, whatever Gemini says (DEC-035):
    a lone word or item, or a list compared with a list in the notes ("DHCP, DNS, and more"
    against "routing, DHCP, and NAT"), which only differ in which items they name."""
    if len(idea.student_quote.split()) < MIN_WRONG_IDEA_WORDS:
        return False
    return not (is_a_list(idea.student_quote) and is_a_list(idea.notes_quote))


def is_a_list(quote):
    """True if the quote is a list of 3 or more short items (at most 4 words each), separated
    by commas, semicolons, "and", or "or"."""
    items = [item for item in LIST_SEPARATORS.split(quote.strip().rstrip(".")) if item.strip()]
    return len(items) >= 3 and all(len(item.split()) <= 4 for item in items)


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
