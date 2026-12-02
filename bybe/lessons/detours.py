"""Detours inside the Teach Lino chat (DEC-043): after every message, code reads Lino's state and
decides his next step. Never Gemini's opinion, and never to fill a limit.

The Teach Lino chat is the home of every lesson type. After each message, in the chat or inside a
detour, the first rule that applies wins:

    1. Lino believes a wrong idea      stay in (or go back to) the chat, where he questions it
                                       (DEC-038); a detour still waiting for its own answer goes on
    2. a word he didn't understand     Jargon Buster on that word, if it is a term of the concept
       in the latest message           (it appears in the concept's notes) and wasn't asked about
                                       in this session
    3. inside an unfinished detour     the detour goes on (Jargon Buster's next try, or the answer
                                       to Analogy Craft's clarification) while tries are left
    4. after a Teach Lino message:
       he wants clarification          Analogy Craft (a topic still only "mentioned" after at least
                                       two Teach Lino messages, or a simplicity below 0.4)
       he is confident                 Lino Tries It ("Lino gets it"; step 6.4)
    5. otherwise                       the chat goes on (after a detour: "back to teaching")

Limits are a ceiling, never a target (DEC-043 item 5): at most DETOUR_MAX_PER_CONCEPT detours per
concept in a session, one Analogy Craft, and never the same word twice. Skipped detours count.

Dev options (/devoptions, only while the server runs in debug mode): a detour forced from the dev
panel is a mark on the latest message (needs["dev_detour"], with the number of steps the concept
had then); it is chosen first, whatever the rules and limits, until something new happens.

A detour is a run of messages of one detour lesson type (and, for Jargon Buster, one word). Lino
leads the student into it without asking (item 3); "Skip this" marks the message after which it
was chosen (needs["skipped"]), so the chat goes on and the choice isn't made again. Lino Tries It
has no messages (picking isn't teaching): its LinoTry rows join the history as steps of their own.
"""

from types import SimpleNamespace

from bybe.lessons.lesson_kinds import FOLLOW_UP_TYPES as DETOUR_TYPES
from bybe.lessons.lesson_kinds import teach_lino_messages
from bybe.lessons.listening import still_believed
from bybe.lessons.quotes import quote_found

BUILT_DETOURS = ("jargon", "analogy", "tries_it")  # steps 6.1, 6.3, and 6.4
ONCE_PER_CONCEPT = ("analogy", "tries_it")  # at most one of each per concept in a session
DETOUR_MAX_PER_CONCEPT = 3
UNCLEAR_SIMPLICITY = 0.4  # below this, Lino would like the idea explained another way
ANALOGY_AFTER_MESSAGES = 2  # Teach Lino messages heard before a "mentioned" topic asks for one

# What Lino says when he leads the student into a detour (no Gemini request). The line is picked by
# the concept, so it stays the same when the page is opened again.
JARGON_LINES = (
    'Wait, I keep tripping over "{term}"... what does it mean? Can you bust that jargon for me?',
    'Before we go on: what does "{term}" mean? Can you explain it in a sentence or two?',
    'Quack... "{term}" still sounds like a big word to me. Can you bust it for me?',
)
TRIES_LINES = (
    "Ooh, I think I've got it! Can I try it myself? Tell me if I get something wrong.",
    "Wait, let me try this on my own... Can you check my work?",
    "I want to try it myself! Watch me, and tell me if I mess up.",
)
ANALOGY_LINES = (
    "I think I'm almost there... but I can't quite picture {title} yet. "
    "Could you compare it to something I already know?",
    "Hmm, {title} still feels a bit fuzzy to me. Is it like something from everyday life?",
    "Can you help me picture {title}? What's something familiar that works the same way?",
)


def detour_key(attempt):
    """What makes a run of detour messages one detour: its type, and Jargon Buster's word. Each
    Lino Tries It is a detour of its own, even right after another one."""
    if attempt.lesson_type == "tries_it":
        return "tries_it", str(attempt.lino_try.id)
    needs = attempt.needs or {}
    term = needs.get("term", "") if attempt.lesson_type == "jargon" else ""
    return attempt.lesson_type, term.casefold()


def detours_in(attempts):
    """The detours among a concept's lessons, oldest first: (kind, term, [its messages])."""
    found = []
    previous = None
    for attempt in attempts:
        if attempt.lesson_type not in DETOUR_TYPES:
            previous = None
            continue
        key = detour_key(attempt)
        if previous == key and found:
            found[-1][2].append(attempt)
        else:
            term = (attempt.needs or {}).get("term") if attempt.lesson_type == "jargon" else None
            found.append((attempt.lesson_type, term, [attempt]))
        previous = key
    return found


def skipped_detours(attempts):
    """The detours the student skipped: the needs["skipped"] marks, oldest first."""
    return [attempt.needs["skipped"] for attempt in attempts if (attempt.needs or {}).get("skipped")]


def finished(attempt):
    """True when this detour message ended its detour: the word busted (Jargon Buster), or Lino
    made the connection without needing a clarification (Analogy Craft)."""
    needs = attempt.needs or {}
    return bool(needs.get("understood") or needs.get("done"))


def max_tries(kind, config):
    """How many messages one detour of this kind may have (Lino Tries It: one try, which stays
    open until it is solved)."""
    if kind == "tries_it":
        return 2
    return config["JARGON_MAX_MESSAGES" if kind == "jargon" else "ANALOGY_MAX_MESSAGES"]


def try_step(lino_try):
    """A LinoTry as a step of the concept's history, like a detour message."""
    needs = {"done": lino_try.solved or not lino_try.fits}
    if lino_try.skipped:
        needs["skipped"] = {"kind": "tries_it", "term": None, "line": ""}
    return SimpleNamespace(
        lesson_type="tries_it", needs=needs, explanation="", simplicity=None,
        created_at=lino_try.created_at, lino_try=lino_try,
    )


def concept_history(teaching_session, concept):
    """The session's messages about a concept and its Lino Tries It steps, oldest first."""
    steps = [a for a in teaching_session.attempts if a.concept_id == concept.id]
    steps += [try_step(t) for t in teaching_session.tries if t.concept_id == concept.id]
    return sorted(steps, key=lambda step: step.created_at)


def next_detour(attempts, concept, config, built=BUILT_DETOURS):
    """Lino's next step after the latest message about this concept in the session: None (the chat
    goes on) or {"kind", "term", "started"} ("started" when it continues a detour already begun).
    """
    if not attempts:
        return None
    forced = forced_detour(attempts, config)
    if forced:
        return forced
    last = attempts[-1]
    if (last.needs or {}).get("skipped"):
        return None
    detours, skipped = detours_in(attempts), skipped_detours(attempts)
    in_detour = last.lesson_type in DETOUR_TYPES
    current = detours[-1] if in_detour else None
    can_continue = (
        current is not None
        and not finished(last)
        and len(current[2]) < max_tries(current[0], config)
    )

    # 1. A believed wrong idea: back to the chat, unless a detour waits for its own answer
    if still_believed(attempt.needs for attempt in attempts):
        return continuing(current) if can_continue else None

    started = len(detours) + len(skipped)

    def can_start(kind):
        if kind not in built or started >= DETOUR_MAX_PER_CONCEPT:
            return False
        if kind in ONCE_PER_CONCEPT:
            used = [d for d in detours if d[0] == kind]
            return not used and not any(s.get("kind") == kind for s in skipped)
        return True

    # 2. A word from the latest message that he didn't understand, and that matters
    term = new_term(last, concept, attempts)
    if term and can_start("jargon"):
        return {"kind": "jargon", "term": term, "started": False}

    # 3. An unfinished detour goes on
    if in_detour:
        return continuing(current) if can_continue else None

    # 4. After a Teach Lino message: clarification, then confidence
    messages = teach_lino_messages(attempts)
    needs = last.needs or {}
    mentioned = "mentioned" in (needs.get("topics") or {}).values()
    unclear = last.simplicity is not None and last.simplicity < UNCLEAR_SIMPLICITY
    if (mentioned and len(messages) >= ANALOGY_AFTER_MESSAGES or unclear) and can_start("analogy"):
        return {"kind": "analogy", "term": None, "started": False}
    if needs.get("lino_gets_it") and can_start("tries_it"):
        return {"kind": "tries_it", "term": None, "started": False}
    return None


def forced_detour(attempts, config):
    """A detour forced from the dev options, while the server runs in debug mode and nothing new
    has happened since: {"kind", "term", "format", "started": False}, or None."""
    if not config.get("DEBUG"):
        return None
    for step in reversed(attempts):
        mark = (step.needs or {}).get("dev_detour") if step.lesson_type != "tries_it" else None
        if mark:
            if mark.get("steps") != len(attempts):
                return None
            return {"kind": mark["kind"], "term": mark.get("term"), "format": mark.get("format"),
                    "started": False}
    return None


def continuing(detour):
    kind, term, _ = detour
    return {"kind": kind, "term": term, "started": True}


def asked_terms(attempts):
    """The words already asked about in this session (busted, tried, or skipped), lowercased."""
    asked = {
        (attempt.needs or {}).get("term", "").casefold()
        for attempt in attempts
        if attempt.lesson_type == "jargon"
    }
    asked |= {
        (skip.get("term") or "").casefold()
        for skip in skipped_detours(attempts)
        if skip.get("kind") == "jargon"
    }
    return asked - {""}


def new_term(message, concept, attempts):
    """The first word the latest message used that Lino didn't understand, that is a term of the
    concept (it appears in its notes), and that wasn't asked about before; or None."""
    asked = asked_terms(attempts)
    for term in (message.needs or {}).get("unexplained_terms", []):
        if term.casefold() not in asked and quote_found(term, concept.content):
            return term
    return None


def detour_for(teaching_session, concept, config):
    """The detour Lino leads the student into now for a concept in an open session, or None:
    {"kind", "term", "line", "tries_left", "started"}. "line" is what Lino says to start it
    ("" when it goes on: his last reply already asks)."""
    attempts = concept_history(teaching_session, concept)
    choice = next_detour(attempts, concept, config)
    if choice is None:
        return None
    kind = choice["kind"]
    if choice["started"]:
        used = len(detours_in(attempts)[-1][2])
        return {**choice, "line": "", "tries_left": max_tries(kind, config) - used}
    return {**choice, "line": lead_line(kind, concept, choice["term"]),
            "tries_left": max_tries(kind, config)}


def lead_line(kind, concept, term=None):
    """What Lino says when he leads the student into a detour."""
    if kind == "jargon":
        return JARGON_LINES[concept.id % len(JARGON_LINES)].format(term=term)
    if kind == "analogy":
        return ANALOGY_LINES[concept.id % len(ANALOGY_LINES)].format(title=concept.title)
    if kind == "tries_it":
        return TRIES_LINES[concept.id % len(TRIES_LINES)]
    return ""

