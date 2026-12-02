"""The kinds of lessons saved for a concept, and what the rest of Bybe reads from them (DEC-042).

Every saved TeachingAttempt is one message. Teach Lino's back-and-forth is stored as "feynman"
(DEC-042 item 8); a follow-up's messages have their own lesson type ("jargon" for Jargon Buster).
Several parts of Bybe read "the conversation's latest state" (the topic guide, missing points,
"Lino gets it"): that comes from the latest Teach Lino message only, never from a follow-up.
"""

TEACH_LINO = "feynman"
FOLLOW_UP_TYPES = ("jargon", "analogy", "tries_it")


def teach_lino_messages(attempts):
    """The Teach Lino messages among a concept's lessons, oldest first."""
    return [attempt for attempt in attempts if attempt.lesson_type == TEACH_LINO]


def latest_teach_needs(attempts):
    """What Lino needs after the latest Teach Lino message ({} if there is none): its topic
    guide, missing points, and "Lino gets it" describe the whole conversation."""
    messages = teach_lino_messages(attempts)
    return (messages[-1].needs or {}) if messages else {}


def busted_terms(attempts):
    """The words the student explained in a Jargon Buster that Lino understood, lowercased."""
    return {
        attempt.needs["term"].casefold()
        for attempt in attempts
        if attempt.lesson_type == "jargon" and (attempt.needs or {}).get("understood")
    }
