"""The Active Pool and choosing a module's concepts in the Library (DEC-029).

The Library prepares modules; all teaching happens in the Active Pool ("Amendment: simpler Library
and Active Pool"). A concept is **active** while it is ticked and its module is in the pool, and only
active concepts can be taught. A module's concepts can be ticked or unticked only while the module
is out of the pool.

Removing a module from the pool **sets aside** its learned concepts: Lino's memory keeps their
ladder steps and records the day, so their Mastery Points stay frozen for 30 days (step 5.5).
Returning the module makes the ones that came due while it was paused due today; the others keep
their review dates.

today is a Manila calendar day. The callers commit.
"""

from bybe.extensions import db
from bybe.models import ConceptProgress, PoolModule
from bybe.progress.mastery import concept_points

# What a ticked concept in the pool needs, most important first (the session builder's order)
NEEDS_FIXING, DUE, NEW, PRACTICE = "needs_fixing", "due", "new", "practice"
STATUS_ORDER = (NEEDS_FIXING, DUE, NEW, PRACTICE)


class PoolError(Exception):
    """A pool or ticking request that can't be done, with a friendly message."""

    def __init__(self, error_code, message):
        super().__init__(message)
        self.error_code = error_code
        self.message = message


def pool_of(user_id):
    """The student's pool, oldest first."""
    return db.session.scalars(
        db.select(PoolModule).where(PoolModule.user_id == user_id).order_by(PoolModule.id)
    ).all()


def pool_module_ids(user_id):
    return {entry.study_module_id for entry in pool_of(user_id)}


def is_active(concept, pool_ids):
    """Is the concept ticked and its module in the pool? pool_ids: from pool_module_ids."""
    return concept.included and concept.study_module_id in pool_ids


def memories_of(user_id, concepts):
    """{concept id: ConceptProgress} for the given concepts Lino has learned."""
    ids = [concept.id for concept in concepts]
    if not ids:
        return {}
    rows = db.session.scalars(
        db.select(ConceptProgress).where(
            ConceptProgress.user_id == user_id, ConceptProgress.concept_id.in_(ids)
        )
    )
    return {row.concept_id: row for row in rows}


def concept_status(memory, today):
    """needs_fixing, due, new, or practice (learned and not due yet)."""
    if memory is None:
        return NEW
    if memory.next_review_on > today:
        return PRACTICE
    return NEEDS_FIXING if memory.has_wrong_idea else DUE


# ---------------------------------------------------------------- the pool


def add_to_pool(user_id, module, config, today):
    """Add or return a module. Adding one that is already in the pool changes nothing.

    Raises PoolError (POOL_FULL).
    """
    pool = pool_of(user_id)
    if any(entry.study_module_id == module.id for entry in pool):
        return
    limit = config["POOL_MAX_MODULES"]
    if len(pool) >= limit:
        raise PoolError(
            "POOL_FULL",
            f"Studying Now already has {limit} modules. Remove one to make room for this one.",
        )

    db.session.add(PoolModule(user_id=user_id, study_module_id=module.id))
    memories = memories_of(user_id, module.concepts)
    for concept in module.concepts:
        memory = memories.get(concept.id)
        if concept.included and memory is not None:
            memory.set_aside_on = None
            # Came due while paused: due today (paused days never count as overdue)
            memory.next_review_on = max(memory.next_review_on, today)


def remove_from_pool(user_id, entry, today):
    """Take a module out of the pool (pausing it). Its learned concepts are set aside."""
    for memory in memories_of(user_id, entry.study_module.concepts).values():
        if memory.set_aside_on is None:  # an earlier day is kept
            memory.set_aside_on = today
    db.session.delete(entry)


def set_included(user_id, concept, included):
    """Tick or untick a concept in the Library. Raises PoolError (MODULE_IN_POOL).

    Its module is out of the pool, so a learned concept is already set aside either way.
    """
    if concept.study_module_id in pool_module_ids(user_id):
        raise PoolError(
            "MODULE_IN_POOL",
            "Remove this module from Studying Now to change its concepts.",
        )
    concept.included = included


# ---------------------------------------------------------------- what the pool shows


def concepts_by_status(user_id, module, today, config):
    """A pool module's ticked concepts with their status, most important first.

    Each: {concept_id, title, status, next_review_on, days_overdue, mastery_points}. Unticked
    concepts are left out.
    """
    ticked = [concept for concept in module.concepts if concept.included]
    memories = memories_of(user_id, ticked)
    listed = []
    for concept in ticked:
        memory = memories.get(concept.id)
        status = concept_status(memory, today)
        overdue = (today - memory.next_review_on).days if memory and status != PRACTICE else 0
        listed.append(
            {
                "concept_id": concept.id,
                "title": concept.title,
                "status": status,
                "next_review_on": memory.next_review_on.isoformat() if memory else None,
                "days_overdue": max(overdue, 0),
                "mastery_points": concept_points(memory, today, config),
            }
        )
    # Most overdue first within needs fixing and due; module order otherwise (a stable sort)
    listed.sort(key=lambda item: (STATUS_ORDER.index(item["status"]), -item["days_overdue"]))
    return listed


def status_counts(listed):
    """How many concepts need fixing, are due, and are new."""
    return {
        status: sum(1 for item in listed if item["status"] == status)
        for status in (NEEDS_FIXING, DUE, NEW)
    }


def pool_summary(user_id, config, today):
    """The pool as the app shows it, with what each module needs."""
    modules = []
    for entry in pool_of(user_id):
        concepts = entry.study_module.concepts
        included = sum(1 for concept in concepts if concept.included)
        counts = status_counts(concepts_by_status(user_id, entry.study_module, today, config))
        modules.append(
            {
                "id": entry.study_module_id,
                "title": entry.study_module.title,
                "subject_area": entry.study_module.subject_area,
                "concept_count": len(concepts),
                "included_count": included,
                # Ticked concepts Lino has learned at least once (DEC-037's module progress);
                # retention shows separately, in the due and needs-fixing counts
                "introduced_count": included - counts[NEW],
                "counts": counts,
            }
        )
    return {"modules": modules, "max_modules": config["POOL_MAX_MODULES"]}
