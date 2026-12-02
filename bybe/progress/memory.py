"""Lino's memory per concept (DEC-029): the review ladder, updated when a session is finished.

remember_session is called by finish_session before its commit, after award_session (which
reads each concept's last score from this memory to count improvements).
"""

from bybe.extensions import db
from bybe.lessons.lesson_kinds import busted_terms, latest_teach_needs
from bybe.models import ConceptProgress
from bybe.progress.pool import is_active, pool_module_ids
from bybe.progress.rules import manila_day, next_ladder_step

# The needs Lino keeps from the last lesson on a concept (wrong ideas come from the grading results)
CARRIED_NEEDS = ("unsure_ideas", "missing_points", "unexplained_terms")


def concept_memories(user_id, concept_ids):
    """{concept id: ConceptProgress} for the concepts this student has had graded before."""
    if not concept_ids:
        return {}
    rows = db.session.scalars(
        db.select(ConceptProgress).where(
            ConceptProgress.user_id == user_id,
            ConceptProgress.concept_id.in_(concept_ids),
        )
    )
    return {row.concept_id: row for row in rows}


def last_correct(user_id, concept_ids):
    """{concept id: correct answers the last time that concept was graded}, from Lino's memory."""
    return {
        concept_id: memory.last_correct
        for concept_id, memory in concept_memories(user_id, concept_ids).items()
    }


def open_needs(concept_result, attempts):
    """What Lino still needs about a concept after this session: from the latest Teach Lino
    message, without the words a Jargon Buster busted (DEC-042)."""
    concept_id = concept_result["concept_id"]
    lessons = [attempt for attempt in attempts if attempt.concept_id == concept_id]
    last_needs = latest_teach_needs(lessons)
    needs = {"wrong_ideas": concept_result["lino_believes"]}
    for name in CARRIED_NEEDS:
        needs[name] = list(last_needs.get(name, []))
    busted = busted_terms(lessons)
    # A word skipped in Jargon Buster stays for next time (DEC-043 item 3)
    for lesson in lessons:
        skipped = (lesson.needs or {}).get("skipped") or {}
        if skipped.get("kind") == "jargon" and skipped.get("term"):
            if skipped["term"].casefold() not in {t.casefold() for t in needs["unexplained_terms"]}:
                needs["unexplained_terms"].append(skipped["term"])
    needs["unexplained_terms"] = [
        term for term in needs["unexplained_terms"] if term.casefold() not in busted
    ]
    return needs


def remember_session(teaching_session, results, config, now):
    """Move each graded concept on the review ladder. Returns the ConceptProgress rows.

    now is the finish time (UTC). Sessions without an owner (from before accounts) change nothing.
    """
    if teaching_session.user_id is None:
        return []

    today = manila_day(now)
    concept_ids = [concept["concept_id"] for concept in results["concepts"]]
    memories = concept_memories(teaching_session.user_id, concept_ids)
    concepts = {attempt.concept_id: attempt.concept for attempt in teaching_session.attempts}
    pool_ids = pool_module_ids(teaching_session.user_id)
    updated = []

    for result in results["concepts"]:
        memory = memories.get(result["concept_id"])
        step, next_review_on = next_ladder_step(
            memory.step if memory else None,
            memory.next_review_on if memory else None,
            result["correct"],
            result["out_of"],
            bool(result["lino_believes"]),
            today,
            config,
        )
        if memory is None:
            memory = ConceptProgress(
                user_id=teaching_session.user_id,
                concept_id=result["concept_id"],
                times_graded=0,
            )
            db.session.add(memory)
        memory.step = step
        memory.next_review_on = next_review_on
        memory.last_graded_on = today
        memory.times_graded += 1
        memory.last_correct = result["correct"]
        memory.last_out_of = result["out_of"]
        memory.open_needs = open_needs(result, teaching_session.attempts)
        # Lessons are only taught in the pool, but its module may have been removed before finish:
        # then the concept is set aside (an earlier day is kept)
        active = is_active(concepts[result["concept_id"]], pool_ids)
        memory.set_aside_on = None if active else (memory.set_aside_on or today)
        updated.append(memory)

    return updated
