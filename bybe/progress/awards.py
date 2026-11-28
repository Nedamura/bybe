"""Awarding progress when a session is finished (DEC-029).

award_session is called by finish_session before its commit, so the grading results and the
progress are saved together or not at all.
"""

from bybe.extensions import db
from bybe.models import TeachingSession, User, XPAward
from bybe.progress.rules import (
    level_for,
    level_progress,
    lino_stage,
    manila_day,
    next_streak,
    session_xp,
    shown_streak,
)


def award_session(teaching_session, results, config, now):
    """Award XP, the streak, and Lino's growth for a graded session. Returns the XPAward.

    now is the finish time (UTC). Sessions without an owner (from before accounts) earn nothing.
    """
    user = db.session.get(User, teaching_session.user_id) if teaching_session.user_id else None
    if user is None:
        return None

    today = manila_day(now)
    first_session_today = not db.session.scalar(
        db.select(XPAward.id)
        .where(XPAward.user_id == user.id, XPAward.manila_day == today)
        .limit(1)
    )
    concept_ids = [concept["concept_id"] for concept in results["concepts"]]
    previous = previous_correct(user.id, concept_ids, teaching_session.id)
    xp = session_xp(results, len(teaching_session.attempts), previous, config)
    awarded = xp["base"] * config["FIRST_SESSION_MULTIPLIER"] if first_session_today else xp["base"]

    had_finished_before = user.last_study_day is not None
    level_before = level_for(user.total_xp, config)
    stage_before = lino_stage(had_finished_before, level_before, config)

    user.total_xp += awarded
    user.streak = next_streak(user.last_study_day, today, user.streak)
    user.best_streak = max(user.best_streak, user.streak)
    user.last_study_day = today

    level_after = level_for(user.total_xp, config)
    award = XPAward(
        user_id=user.id,
        teaching_session=teaching_session,
        manila_day=today,
        teaching_xp=xp["teaching"],
        seatwork_xp=xp["seatwork"],
        improvement_xp=xp["improvement"],
        base_xp=xp["base"],
        doubled=first_session_today,
        xp_awarded=awarded,
        total_xp_after=user.total_xp,
        level_before=level_before,
        level_after=level_after,
        lino_stage_before=stage_before,
        lino_stage_after=lino_stage(True, level_after, config),
        streak_after=user.streak,
        best_streak_after=user.best_streak,
    )
    db.session.add(award)
    return award


def previous_correct(user_id, concept_ids, current_session_id):
    """{concept id: correct answers} from the last earlier finished session grading each concept."""
    wanted = set(concept_ids)
    found = {}
    earlier = db.session.scalars(
        db.select(TeachingSession)
        .where(
            TeachingSession.user_id == user_id,
            TeachingSession.finished_at.is_not(None),
            TeachingSession.id != current_session_id,
        )
        .order_by(TeachingSession.finished_at.desc(), TeachingSession.id.desc())
    )
    for session in earlier:
        for concept in (session.results or {}).get("concepts", []):
            concept_id = concept.get("concept_id")
            if concept_id in wanted and concept_id not in found:
                found[concept_id] = concept.get("correct", 0)
        if len(found) == len(wanted):
            break
    return found


def progress_summary(user, config, today):
    """The student's progress as the profile shows it today."""
    level = level_progress(user.total_xp, config)
    return {
        "total_xp": user.total_xp,
        "level": level,
        "lino_stage": lino_stage(user.last_study_day is not None, level["level"], config),
        "streak": {
            "days": shown_streak(user.last_study_day, today, user.streak),
            "best": user.best_streak,
        },
    }
