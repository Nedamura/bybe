"""Mastery Points and ranks (DEC-029, step 5.5a).

Mastery Points (MP) measure what Lino remembers, so they are worked out from Lino's memory and
today's date whenever they are shown (nothing runs overnight):
- a concept gets 1, 2, 4, 6, or 10 MP from its step on the review ladder; never taught: 0;
- an overdue concept loses 1 MP per overdue day, never below 1;
- a set-aside concept (unticked, or its module out of the pool) keeps the MP it had for 30 days,
  then loses 1 MP per week, never below 1.

The rank comes from the total MP. Ranking up is immediate; ranking down happens one tier at a
time, only after RANK_DOWN_DAYS days in a row below the rank (with a warning first). The rank is
checked when a session is finished and when the student opens the app.
"""

from datetime import timedelta

from bybe.extensions import db
from bybe.models import ConceptProgress


def concept_points(memory, today, config):
    """A concept's Mastery Points today. memory: its ConceptProgress, or None if never taught."""
    if memory is None:
        return 0
    points = config["MASTERY_POINTS_BY_STEP"][memory.step]

    if memory.set_aside_on is None:
        overdue_days = (today - memory.next_review_on).days
        return max(1, points - max(overdue_days, 0))

    # Set aside: frozen at what it had that day, then a slow fade after SET_ASIDE_FROZEN_DAYS
    overdue_then = (memory.set_aside_on - memory.next_review_on).days
    frozen = max(1, points - max(overdue_then, 0))
    days_aside = (today - memory.set_aside_on).days
    fading_days = days_aside - config["SET_ASIDE_FROZEN_DAYS"]
    lost = fading_days // config["SET_ASIDE_FADE_DAYS"] if fading_days > 0 else 0
    return max(1, frozen - lost)


def total_points(user_id, today, config):
    """The student's total Mastery Points across everything taught."""
    memories = db.session.scalars(
        db.select(ConceptProgress).where(ConceptProgress.user_id == user_id)
    )
    return sum(concept_points(memory, today, config) for memory in memories)


def points_by_concept(user_id, concept_ids, today, config):
    """{concept id: Mastery Points today} for the given concepts (0 for one never taught)."""
    if not concept_ids:
        return {}
    memories = db.session.scalars(
        db.select(ConceptProgress).where(
            ConceptProgress.user_id == user_id, ConceptProgress.concept_id.in_(concept_ids)
        )
    )
    found = {memory.concept_id: concept_points(memory, today, config) for memory in memories}
    return {concept_id: found.get(concept_id, 0) for concept_id in concept_ids}


def memory_summary(user_id, today, config):
    """What Lino remembers, for the Profile's "Lino's memory" box (2026-12-02):
    - learned: every concept he has learned (studied now or set aside);
    - mastered: those on the top step of the review ladder;
    - due: concepts still being studied whose review is due today or earlier;
    - mixed_up: concepts still being studied where he still believes a wrong idea;
    - ladder: how many learned concepts sit on each step, with the step's days between reviews.
    Set-aside concepts aren't reviewed, so they never count as due or mixed up."""
    memories = list(db.session.scalars(
        db.select(ConceptProgress).where(ConceptProgress.user_id == user_id)
    ))
    ladder = config["REVIEW_LADDER_DAYS"]
    studying = [memory for memory in memories if memory.set_aside_on is None]
    return {
        "learned": len(memories),
        "mastered": sum(1 for memory in memories if memory.step == len(ladder) - 1),
        "due": sum(1 for memory in studying if memory.next_review_on <= today),
        "mixed_up": sum(1 for memory in studying if memory.has_wrong_idea),
        "ladder": [
            {"days": days, "count": sum(1 for memory in memories if memory.step == step)}
            for step, days in enumerate(ladder)
        ],
    }


def earned_rank(points, config):
    """The index (0 to 19) of the highest rank these points reach."""
    earned = 0
    for index, (_, needed) in enumerate(config["RANKS"]):
        if points >= needed:
            earned = index
    return earned


def update_rank(user, points, today, config):
    """Move the student's shown rank: up at once, down one tier after RANK_DOWN_DAYS below it."""
    earned = earned_rank(points, config)
    if earned >= user.rank_index:
        user.rank_index = earned  # ranking up is immediate
        user.rank_below_since = None
        return
    if user.rank_below_since is None:
        user.rank_below_since = today  # the warning starts today
        return
    if (today - user.rank_below_since).days >= config["RANK_DOWN_DAYS"]:
        user.rank_index -= 1  # one tier at a time
        # Still below the new rank: its own 7 days start now
        user.rank_below_since = today if earned < user.rank_index else None


def rank_summary(user, points, config):
    """The rank as the profile shows it, with the next rank and any warning."""
    ranks = config["RANKS"]
    name, needed = ranks[user.rank_index]
    following = ranks[user.rank_index + 1] if user.rank_index + 1 < len(ranks) else None
    warning = None
    if user.rank_below_since is not None:
        drops_on = user.rank_below_since + timedelta(days=config["RANK_DOWN_DAYS"])
        warning = {"points_needed": needed, "drops_on": drops_on.isoformat()}
    return {
        "mastery_points": points,
        "rank": {"name": name, "tier": user.rank_index + 1, "points_needed": needed},
        "next_rank": {"name": following[0], "points_needed": following[1]} if following else None,
        "rank_warning": warning,
    }


def refresh_rank(user, today, config):
    """Work out the student's MP today, update the rank, and return the rank summary."""
    points = total_points(user.id, today, config)
    update_rank(user, points, today, config)
    return rank_summary(user, points, config)
