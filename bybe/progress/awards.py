"""Awarding progress when a session is finished (DEC-029).

award_session is called by finish_session before its commit, so the grading results and the
progress are saved together or not at all.
"""

from bybe.extensions import db
from bybe.models import User, XPAward
from bybe.progress.mastery import refresh_rank
from bybe.progress.memory import last_correct
from bybe.progress.rules import (
    level_for,
    level_progress,
    lino_stage,
    manila_day,
    next_streak,
    session_xp,
    shown_streak,
)
from bybe.progress.titles import titles_summary, update_titles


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
    previous = last_correct(user.id, concept_ids)  # read before remember_session updates it
    # A lesson is one concept taught, however many messages it took (DEC-031 item 4, DEC-033)
    lessons_taught = len({attempt.concept_id for attempt in teaching_session.attempts})
    xp = session_xp(results, lessons_taught, previous, config)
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


def mastery_at_finish(award, config, now):
    """Check the rank and titles after a session's memory is saved, noting them on the award.

    Called by finish_session after remember_session, because the ladder moves change the MP.
    """
    if award is None:
        return
    user = db.session.get(User, award.user_id)
    today = manila_day(now)
    names = [name for name, _ in config["RANKS"]]
    before = user.rank_index
    refresh_rank(user, today, config)
    award.rank_before, award.rank_after = names[before], names[user.rank_index]
    award.ranked_up = user.rank_index > before
    award.title_events = update_titles(user.id, today, config)


def progress_summary(user, config, today):
    """The student's progress as the profile shows it today. Also checks the rank and titles
    (the caller commits)."""
    level = level_progress(user.total_xp, config)
    mastery = refresh_rank(user, today, config)
    update_titles(user.id, today, config)
    return {
        "mastery": mastery,
        "titles": titles_summary(user.id, today, config),
        "total_xp": user.total_xp,
        "level": level,
        "lino_stage": lino_stage(user.last_study_day is not None, level["level"], config),
        "streak": {
            "days": shown_streak(user.last_study_day, today, user.streak),
            "best": user.best_streak,
        },
    }
