"""The Active Pool and choosing a module's concepts in the Library (DEC-029).

A concept Lino has learned is **active** while it is ticked and its module is in the pool. When it
stops being active it is **set aside**: Lino's memory keeps its ladder step and records the day,
so its Mastery Points can stay frozen for 30 days (step 5.5). When it becomes active again it is
due for review today, on the same step.

today is a Manila calendar day. The callers commit.
"""

from bybe.extensions import db
from bybe.models import ConceptProgress, PoolModule


class PoolFull(Exception):
    """The Active Pool already holds the most modules allowed."""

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


def set_aside(memory, today):
    """Freeze a learned concept from today, unless it was already set aside earlier."""
    if memory.set_aside_on is None:
        memory.set_aside_on = today


def bring_back(memory, today):
    """A set-aside concept is active again: due today, keeping its ladder step."""
    if memory.set_aside_on is not None:
        memory.set_aside_on = None
        memory.next_review_on = today


def add_to_pool(user_id, module, config, today):
    """Add a module to the pool. Its ticked learned concepts are due today.

    Adding a module that is already in the pool changes nothing. Raises PoolFull.
    """
    pool = pool_of(user_id)
    if any(entry.study_module_id == module.id for entry in pool):
        return
    limit = config["POOL_MAX_MODULES"]
    if len(pool) >= limit:
        raise PoolFull(
            "POOL_FULL",
            f"Your Active Pool already has {limit} modules. Remove one to make room for this one.",
        )

    db.session.add(PoolModule(user_id=user_id, study_module_id=module.id))
    memories = memories_of(user_id, module.concepts)
    for concept in module.concepts:
        if concept.included and concept.id in memories:
            bring_back(memories[concept.id], today)


def remove_from_pool(user_id, entry, today):
    """Take a module out of the pool (pausing it). Its learned concepts are set aside."""
    for memory in memories_of(user_id, entry.study_module.concepts).values():
        set_aside(memory, today)
    db.session.delete(entry)


def set_included(user_id, concept, included, today):
    """Tick or untick a concept in the Library. Lino's memory of it is kept either way."""
    if concept.included == included:
        return
    concept.included = included
    memory = memories_of(user_id, [concept]).get(concept.id)
    if memory is None:
        return  # never taught: nothing to freeze or bring back
    if is_active(concept, pool_module_ids(user_id)):
        bring_back(memory, today)
    else:
        set_aside(memory, today)


def pool_summary(user_id, config):
    """The pool as the app shows it."""
    modules = []
    for entry in pool_of(user_id):
        concepts = entry.study_module.concepts
        modules.append(
            {
                "id": entry.study_module_id,
                "title": entry.study_module.title,
                "concept_count": len(concepts),
                "included_count": sum(1 for concept in concepts if concept.included),
            }
        )
    return {"modules": modules, "max_modules": config["POOL_MAX_MODULES"]}
