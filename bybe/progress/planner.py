"""The session builder (DEC-029): plans a session from the student's Active Pool.

1. Reviews first, at most PLAN_MAX_REVIEWS: concepts with a wrong idea Lino believes, then the
   most overdue.
2. Then new concepts, in pool order and module order, up to PLAN_MAX_LESSONS lessons in all.
   None while PLAN_NO_NEW_WHEN_OVERDUE or more reviews are overdue.
3. Any room left goes to more reviews.

Lino's lines come from templates, so planning costs no Gemini requests. today is a Manila day.
"""

from bybe.progress.pool import is_active, memories_of, pool_of

REVIEW, NEW = "review", "new"
READY, CATCHING_UP, ALL_CAUGHT_UP = "ready", "catching_up", "all_caught_up"
EMPTY_POOL, NOTHING_TICKED = "empty_pool", "nothing_ticked"

# Several phrasings for each kind of lesson, so Lino doesn't repeat himself
LINES = {
    "new": (
        "I peeked at your notes. What's {title}?",
        "Ooh, {title}! Can you teach me that one?",
        'I keep seeing "{title}" in your notes. What does it mean?',
    ),
    "review": (
        "I think I remember {title}... can you remind me?",
        "Let's see if I still remember {title}!",
        "Can we go over {title} again? I want to keep it in my head.",
    ),
    "wrong_idea": (
        "I'm still a bit mixed up about {title}. Can you help me get it right?",
        "Something about {title} doesn't feel right to me. Can we go over it?",
    ),
}
SITUATION_LINES = {
    READY: "Ready when you are! Let's learn together.",
    EMPTY_POOL: "Add a module to your Active Pool so we can study together!",
    NOTHING_TICKED: "Tick some concepts in your Library so I have something to learn!",
    ALL_CAUGHT_UP: "We're all caught up! Come back when it's time for a review.",
    CATCHING_UP: "I've forgotten a few things. Let's review before we learn anything new!",
}


def lino_line(kind, concept, today):
    """One of Lino's lines for a lesson. The same all day, so a refresh doesn't change it."""
    lines = LINES[kind]
    return lines[(concept.id + today.toordinal()) % len(lines)].format(title=concept.title)


def lesson(concept, reason, kind, today):
    return {
        "concept_id": concept.id,
        "concept_title": concept.title,
        "module_id": concept.study_module_id,
        "module_title": concept.study_module.title,
        "reason": reason,
        "lesson_type": "feynman",  # the only lesson type until Phase 6
        "lino_line": lino_line(kind, concept, today),
    }


def plan_session(user_id, config, today):
    """The planned lessons and the situation, as the app shows them before a session."""
    pool = pool_of(user_id)
    if not pool:
        return plan_reply([], EMPTY_POOL, overdue=0, next_review_on=None)

    pool_ids = {entry.study_module_id for entry in pool}
    concepts = [
        concept
        for entry in pool
        for concept in entry.study_module.concepts
        if is_active(concept, pool_ids)
    ]
    memories = memories_of(user_id, concepts)
    order = {concept.id: n for n, concept in enumerate(concepts)}

    if not concepts:
        return plan_reply([], NOTHING_TICKED, overdue=0, next_review_on=None)

    due = [concept for concept in concepts if is_due(memories, concept, today)]
    due.sort(
        key=lambda concept: (
            not memories[concept.id].has_wrong_idea,  # wrong ideas first
            memories[concept.id].next_review_on,  # then the most overdue
            order[concept.id],
        )
    )
    new = [concept for concept in concepts if concept.id not in memories]
    overdue = sum(1 for concept in due if memories[concept.id].next_review_on < today)
    catching_up = overdue >= config["PLAN_NO_NEW_WHEN_OVERDUE"]

    room = config["PLAN_MAX_LESSONS"]
    reviews = due[: min(room, config["PLAN_MAX_REVIEWS"])]
    news = [] if catching_up else new[: room - len(reviews)]
    reviews = due[: room - len(news)]  # room left over goes to more reviews

    lessons = [
        lesson(concept, REVIEW, review_kind(memories[concept.id]), today) for concept in reviews
    ] + [lesson(concept, NEW, "new", today) for concept in news]

    if not lessons:
        upcoming = [memory.next_review_on for memory in memories.values()]
        return plan_reply([], ALL_CAUGHT_UP, overdue, min(upcoming) if upcoming else None)
    return plan_reply(lessons, CATCHING_UP if catching_up else READY, overdue, None)


def is_due(memories, concept, today):
    """Has Lino learned it, and is its review due today or earlier?"""
    memory = memories.get(concept.id)
    return memory is not None and memory.next_review_on <= today


def review_kind(memory):
    return "wrong_idea" if memory.has_wrong_idea else "review"


def plan_reply(lessons, situation, overdue, next_review_on):
    return {
        "lessons": lessons,
        "situation": situation,
        "lino_line": SITUATION_LINES[situation],
        "overdue_count": overdue,
        "next_review_on": next_review_on.isoformat() if next_review_on else None,
    }
