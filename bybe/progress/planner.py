"""The session builder (DEC-029, DEC-036, DEC-037): plans a session from one Studying Now module.

Sessions start from a module (DEC-037): the student picks a module card, or, with no module given,
Lino plans for the "Next up" module (next_up_entry). Within that module:
1. Reviews first, at most PLAN_MAX_REVIEWS: concepts with a wrong idea Lino believes, then the
   most overdue.
2. Then new concepts in the module's order, up to PLAN_MAX_LESSONS lessons in all. None while
   PLAN_NO_NEW_WHEN_OVERDUE or more of this module's reviews are overdue (catch-up per module).
3. Any room left goes to more reviews.

Or the student chooses one pool module and up to PLAN_MAX_LESSONS of its ticked concepts
("Choose what to teach", plan_chosen). Since DEC-044 a session is one concept (PLAN_MAX_LESSONS
is 1), with Lino's detours inside it.

Lino's lines come from templates, so planning costs no Gemini requests. today is a Manila day.
"""

from datetime import date

from bybe.progress.pool import (
    PRACTICE,
    PoolError,
    concept_status,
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
    EMPTY_POOL: "Add a module to Studying Now so we can study together!",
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


def plan_session(user_id, config, today, module_id=None):
    """Lino picks: the planned lessons and the situation, as the app shows them before a session.

    module_id: the Studying Now module to plan from (a module card's Start). None: the "Next up"
    module. Raises PoolError if module_id is not in the student's pool.
    """
    pool = pool_of(user_id)
    if not pool:
        return plan_reply([], EMPTY_POOL, overdue=0, next_review_on=None)
    if module_id is not None:
        entry = next((entry for entry in pool if entry.study_module_id == module_id), None)
        if entry is None:
            raise PoolError("NOT_IN_POOL", "Add this module to Studying Now to teach it.")
        return plan_module(entry.study_module, user_id, config, today)

    entry = next_up_entry(pool, user_id, today)
    if entry is not None:
        return plan_module(entry.study_module, user_id, config, today)
    # Nothing to teach in any module: nothing ticked, or all caught up
    concepts = [concept for entry in pool for concept in ticked(entry.study_module)]
    if not concepts:
        return plan_reply([], NOTHING_TICKED, overdue=0, next_review_on=None)
    upcoming = [memory.next_review_on for memory in memories_of(user_id, concepts).values()]
    return plan_reply([], ALL_CAUGHT_UP, 0, min(upcoming) if upcoming else None)


def plan_module(module, user_id, config, today):
    """The plan for one Studying Now module (DEC-037): its reviews first, then its new concepts
    in order. The catch-up rule counts this module's overdue reviews only."""
    concepts = ticked(module)
    if not concepts:
        return plan_reply([], NOTHING_TICKED, overdue=0, next_review_on=None, module=module)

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
        return plan_reply(
            [], ALL_CAUGHT_UP, overdue, min(upcoming) if upcoming else None, module=module
        )
    return plan_reply(
        lessons, CATCHING_UP if catching_up else READY, overdue, None, module=module
    )


def ticked(module):
    """The module's ticked concepts, in order (the module is in the pool)."""
    return [concept for concept in module.concepts if concept.included]


def next_up_entry(pool, user_id, today):
    """The most urgent Studying Now module with something to teach today, or None (DEC-037):
    a wrong idea Lino believes first, then the most overdue review, then the module studied
    longest ago (never studied counts as longest ago), then pool order."""
    candidates = []
    for position, entry in enumerate(pool):
        concepts = ticked(entry.study_module)
        memories = memories_of(user_id, concepts)
        due = [memories[concept.id] for concept in concepts if is_due(memories, concept, today)]
        has_new = any(concept.id not in memories for concept in concepts)
        if not due and not has_new:
            continue
        last_studied = max((memory.last_graded_on for memory in memories.values()), default=None)
        candidates.append(
            (
                not any(memory.has_wrong_idea for memory in due),
                min((memory.next_review_on for memory in due), default=date.max),
                last_studied or date.min,
                position,
                entry,
            )
        )
    return min(candidates, key=lambda item: item[:4])[4] if candidates else None


def next_up_module_id(user_id, today):
    """The id of the "Next up" module, or None (for the Teach page's highlighted card)."""
    entry = next_up_entry(pool_of(user_id), user_id, today)
    return entry.study_module_id if entry else None


def plan_chosen(user_id, module, concept_ids, config, today):
    """Choose what to teach: the student's chosen concepts of one pool module, in module order.

    Raises PoolError if the module is not in the pool, or the choice is not 1 to
    PLAN_MAX_LESSONS (one, DEC-044) different ticked concepts of that module.
    """
    if module.id not in pool_module_ids(user_id):
        raise PoolError("NOT_IN_POOL", "Add this module to Studying Now to teach it.")
    limit = config["PLAN_MAX_LESSONS"]
    ticked = {concept.id: concept for concept in module.concepts if concept.included}
    if (
        not isinstance(concept_ids, list)
        or not 1 <= len(concept_ids) <= limit
        or len(set(concept_ids)) != len(concept_ids)
        or not all(
            is_whole_number(concept_id) and concept_id in ticked for concept_id in concept_ids
        )
    ):
        choose = "one ticked concept" if limit == 1 else f"1 to {limit} ticked concepts"
        raise PoolError("BAD_CHOICE", f"Choose {choose} from this module to teach.")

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
    return plan_reply(lessons, CHOSEN, overdue=0, next_review_on=None, module=module)


def is_whole_number(value):
    return isinstance(value, int) and not isinstance(value, bool)  # True is an int in Python


def is_due(memories, concept, today):
    """Has Lino learned it, and is its review due today or earlier?"""
    memory = memories.get(concept.id)
    return memory is not None and memory.next_review_on <= today


def review_kind(memory):
    return "wrong_idea" if memory.has_wrong_idea else "review"


def plan_reply(lessons, situation, overdue, next_review_on, module=None):
    line = summary_line(lessons, module) if situation == READY else SITUATION_LINES[situation]
    return {
        "lessons": lessons,
        "situation": situation,
        "lino_line": line,
        "overdue_count": overdue,
        "next_review_on": next_review_on.isoformat() if next_review_on else None,
        # The module the session is about (DEC-037); None for an empty pool
        "module": {"id": module.id, "title": module.title} if module is not None else None,
    }


def summary_line(lessons, module):
    """Lino's one-line summary of a ready session (DEC-036 item 3), such as
    "Today: 2 new ideas and 1 quick review from Data structures!"."""
    news = sum(1 for item in lessons if item["reason"] == NEW)
    reviews = len(lessons) - news
    parts = []
    if news:
        parts.append(f"{news} new {'idea' if news == 1 else 'ideas'}")
    if reviews:
        parts.append(f"{reviews} quick {'review' if reviews == 1 else 'reviews'}")
    where = f" from {module.title}" if module is not None else ""
    return f"Today: {' and '.join(parts)}{where}!"
