"""Lino's follow-up after a Teach Lino conversation, chosen by code from his state (DEC-042 item 2).

Teach Lino's back-and-forth is the core of every concept. When it ends, Lino may offer one
follow-up for that concept in the session, never forced (item 3):

    Lino's state                          follow-up        signal (code, not Gemini's opinion)
    still believes a wrong idea           none             a believed wrong idea (DEC-038)
    didn't understand a word              Jargon Buster    an unexplained term still open
    wants more clarification              Analogy Craft    a topic only "mentioned", or a
                                                           simplicity score below 0.4
    confident                             Lino Tries It    "Lino gets it"

The first state that applies wins. A follow-up type that isn't built yet is never offered
(BUILT_FOLLOW_UPS); each Phase 6 step adds its type there.
"""

from bybe.lessons.lesson_kinds import FOLLOW_UP_TYPES, busted_terms, teach_lino_messages
from bybe.lessons.listening import still_believed
from bybe.lessons.quotes import quote_found
from bybe.progress.memory import concept_memories

BUILT_FOLLOW_UPS = ("jargon", "analogy")  # steps 6.1 and 6.3; 6.4 adds "tries_it"
UNCLEAR_SIMPLICITY = 0.4  # below this, Lino would like the idea explained another way

# What Lino says when he offers Jargon Buster, in his own words (no Gemini request). The line is
# picked by the concept, so it stays the same when the page is opened again.
JARGON_LINES = (
    'I keep tripping over "{term}"... can you bust that jargon for me?',
    'Before we go on: what does "{term}" mean? Can you explain it in a sentence or two?',
    'Quack... "{term}" still sounds like a big word to me. Can you bust it for me?',
)

# What Lino says when he offers Analogy Craft (he wants more clarification)
ANALOGY_LINES = (
    "I think I'm almost there... but I can't quite picture {title} yet. "
    "Could you compare it to something I already know?",
    "Hmm, {title} still feels a bit fuzzy to me. Is it like something from everyday life?",
    "Can you help me picture {title}? What's something familiar that works the same way?",
)


def open_terms(attempts, remembered=()):
    """The words Lino still doesn't understand, most recent first.

    A word is open from the message that flagged it until a later message uses it again without
    it being flagged (the student then used it in a way Lino followed) or a Jargon Buster busts
    it. remembered: words left open in Lino's memory from an earlier session (DEC-042 item 3),
    which stay open unless this session's messages use them or bust them.
    """
    found = {}  # lowercased word -> the word as the student wrote it, in the order flagged
    messages = teach_lino_messages(attempts)
    for message in messages:
        flagged = {term.casefold(): term for term in message.needs.get("unexplained_terms", [])}
        for key in list(found):
            if key not in flagged and quote_found(found[key], message.explanation):
                del found[key]
        for key, term in flagged.items():
            found.pop(key, None)  # flagged again: it moves to the end (the most recent)
            found[key] = term
    busted = busted_terms(attempts)
    recent = [term for key, term in reversed(found.items()) if key not in busted]
    for term in remembered:
        key = term.casefold()
        used = any(quote_found(term, message.explanation) for message in messages)
        if key not in found and key not in busted and not used and term not in recent:
            recent.append(term)
    return recent


def choose_follow_up(attempts, remembered_terms=(), built=BUILT_FOLLOW_UPS):
    """The follow-up Lino would offer for one concept now, or None.

    attempts: the session's lessons about this concept, oldest first. None before any Teach
    Lino message, and once a follow-up was started for the concept in this session (at most
    one, DEC-042 item 2). Returns {"kind", "term"} ("term" for Jargon Buster only).
    """
    messages = teach_lino_messages(attempts)
    if not messages or any(attempt.lesson_type in FOLLOW_UP_TYPES for attempt in attempts):
        return None
    if still_believed(attempt.needs for attempt in attempts):
        return None  # a wrong idea stays in Teach Lino (the correction ladder, DEC-038)

    latest = messages[-1]
    needs = latest.needs or {}
    terms = open_terms(attempts, remembered_terms)
    wants_clarity = "mentioned" in (needs.get("topics") or {}).values() or (
        latest.simplicity is not None and latest.simplicity < UNCLEAR_SIMPLICITY
    )
    candidates = [
        ("jargon", bool(terms)),
        ("analogy", wants_clarity),
        ("tries_it", bool(needs.get("lino_gets_it"))),
    ]
    for kind, applies in candidates:
        if applies and kind in built:
            return {"kind": kind, "term": terms[0] if kind == "jargon" else None}
    return None


def remembered_terms(user_id, concept_id):
    """The words Lino's memory still lists as not understood for this concept."""
    memory = concept_memories(user_id, [concept_id]).get(concept_id) if user_id else None
    return list((memory.open_needs or {}).get("unexplained_terms", [])) if memory else []


def max_tries(kind, config):
    """How many messages a follow-up of this kind may have."""
    return config["JARGON_MAX_MESSAGES" if kind == "jargon" else "ANALOGY_MAX_MESSAGES"]


def finished_follow_up(attempt):
    """True when this follow-up message ended it: the word busted (Jargon Buster), or Lino made
    the connection without needing a clarification (Analogy Craft)."""
    needs = attempt.needs or {}
    return bool(needs.get("understood") or needs.get("done"))


def follow_up_for(teaching_session, concept, config):
    """The follow-up to show for a concept in an open session, or None:
    {"kind", "term", "line", "tries_left"}.

    A follow-up that was started and not yet finished stays on offer (Jargon Buster with the
    same word) until the student runs out of tries.
    """
    attempts = [a for a in teaching_session.attempts if a.concept_id == concept.id]
    started = [attempt for attempt in attempts if attempt.lesson_type in FOLLOW_UP_TYPES]
    if started:
        kind = started[0].lesson_type
        if any(finished_follow_up(attempt) for attempt in started):
            return None
        tries_left = max_tries(kind, config) - len(started)
        if tries_left <= 0:
            return None
        if kind == "jargon":
            return jargon_offer(concept, started[0].needs["term"], tries_left)
        return offer(kind, concept, tries_left)

    choice = choose_follow_up(attempts, remembered_terms(teaching_session.user_id, concept.id))
    if choice is None:
        return None
    if choice["kind"] == "jargon":
        return jargon_offer(concept, choice["term"], max_tries("jargon", config))
    return offer(choice["kind"], concept, max_tries(choice["kind"], config))


def offer(kind, concept, tries_left):
    """Lino's offer of a follow-up that isn't about one word (Analogy Craft)."""
    lines = ANALOGY_LINES if kind == "analogy" else ("",)
    line = lines[concept.id % len(lines)].format(title=concept.title)
    return {"kind": kind, "term": None, "line": line, "tries_left": tries_left}


def jargon_offer(concept, term, tries_left):
    line = JARGON_LINES[concept.id % len(JARGON_LINES)].format(term=term)
    return {"kind": "jargon", "term": term, "line": line, "tries_left": tries_left}
