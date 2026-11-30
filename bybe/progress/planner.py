"""The session builder (DEC-029): plans a session from the student's Active Pool.

1. Reviews first, at most PLAN_MAX_REVIEWS: concepts with a wrong idea Lino believes, then the
   most overdue.
2. Then new concepts, taking turns between the pool's modules (each in its own order), up to
   PLAN_MAX_LESSONS lessons in all. None while PLAN_NO_NEW_WHEN_OVERDUE or more are overdue.
3. Any room left goes to more reviews.

Or the student chooses one pool module and up to SESSION_MAX_LESSONS of its ticked concepts
("Choose what to teach", plan_chosen).

Lino's lines come from templates, so planning costs no Gemini requests. today is a Manila day.
"""

from bybe.progress.pool import (
    PRACTICE,
    PoolError,
    concept_status,
    is_active,
    memories_of,
    pool_module_ids,
    pool_of,
)

REVIEW, NEW = "review", "new"  # the reasons a lesson is planned; also PRACTICE (not due yet)
READY, CATCHING_UP, ALL_CAUGHT_UP = "ready", "catching_up", "all_caught_up"
EMPTY_POOL, NOTHING_TICKED, CHOSEN = "empty_pool", "nothing_ticked", "chosen"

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
    "practice": (
        "Let's practise {title} again! I want to get even better at it.",
        "More {title}? Yes please!",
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
    CHOSEN: "You picked today's lessons. Let's go!",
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
        # A review of a wrong idea Lino believes: the app tags it "Needs fixing" (screen brief 5)
        "needs_fixing": kind == "wrong_idea",
        "lesson_type": "feynman",  # the only lesson type until Phase 6
        # The topics shown in the topic guide while teaching (DEC-035)
        "key_terms": list(concept.key_terms or []),
        "lino_line": lino_line(kind, concept, today),
    }


def plan_session(user_id, config, today):
    """Lino picks: the planned lessons and the situation, as the app shows them before a session."""
    pool = pool_of(user_id)
    if not pool:
        return plan_reply([], EMPTY_POOL, overdue=0, next_review_on=None)

    pool_ids = {entry.study_module_id for entry in pool}
    by_module = [
        [concept for concept in entry.study_module.concepts if is_active(concept, pool_ids)]
        for entry in pool
    ]
    concepts = [concept for module_concepts in by_module for concept in module_concepts]
    if not concepts:
        return plan_reply([], NOTHING_TICKED, overdue=0, next_review_on=None)

    memories = memories_of(user_id, concepts)
    order = {concept.id: n for n, concept in enumerate(concepts)}

    due = [concept for concept in concepts if is_due(memories, concept, today)]
    due.sort(
        key=lambda concept: (
            not memories[concept.id].has_wrong_idea,  # wrong ideas first
            memories[concept.id].next_review_on,  # then the most overdue
            order[concept.id],
        )
    )
    new = taking_turns(
        [[concept for concept in group if concept.id not in memories] for group in by_module]
    )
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


def taking_turns(groups):
    """One from each group in turn: [[a1, a2], [b1]] gives [a1, b1, a2]."""
    turns = []
    for n in range(max((len(group) for group in groups), default=0)):
        turns.extend(group[n] for group in groups if n < len(group))
    return turns


def plan_chosen(user_id, module, concept_ids, config, today):
    """Choose what to teach: the student's chosen concepts of one pool module, in module order.

    Raises PoolError if the module is not in the pool, or the choice is not 1 to
    SESSION_MAX_LESSONS different ticked concepts of that module.
    """
    if module.id not in pool_module_ids(user_id):
        raise PoolError("NOT_IN_POOL", "Add this module to your Active Pool to teach it.")
    limit = config["SESSION_MAX_LESSONS"]
    ticked = {concept.id: concept for concept in module.concepts if concept.included}
    if (
        not isinstance(concept_ids, list)
        or not 1 <= len(concept_ids) <= limit
        or len(set(concept_ids)) != len(concept_ids)
        or not all(
            is_whole_number(concept_id) and concept_id in ticked for concept_id in concept_ids
        )
    ):
        raise PoolError(
            "BAD_CHOICE", f"Choose 1 to {limit} ticked concepts from this module to teach."
        )

    chosen = [concept for concept in module.concepts if concept.id in set(concept_ids)]
    memories = memories_of(user_id, chosen)
    lessons = []
    for concept in chosen:
        memory = memories.get(concept.id)
        status = concept_status(memory, today)
        if memory is None:
            lessons.append(lesson(concept, NEW, "new", today))
        elif status == PRACTICE:
            lessons.append(lesson(concept, PRACTICE, "practice", today))
        else:
            lessons.append(lesson(concept, REVIEW, review_kind(memory), today))
    return plan_reply(lessons, CHOSEN, overdue=0, next_review_on=None)


def is_whole_number(value):
    return isinstance(value, int) and not isinstance(value, bool)  # True is an int in Python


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
