"""The progression rules of DEC-029, as plain functions without the database.

config is the app's config (or a dict with the same settings).
"""

from datetime import UTC, timedelta, timezone

# The Philippines has no daylight saving time, so a fixed offset is exact (no time-zone data needed)
MANILA = timezone(timedelta(hours=8), "Asia/Manila")

EGG, DUCKLING, YOUNG_DUCK, ADULT_DUCK = "egg", "duckling", "young_duck", "adult_duck"


def manila_day(utc_moment):
    """The calendar day in Manila for a stored UTC time (stored without time-zone info)."""
    return utc_moment.replace(tzinfo=UTC).astimezone(MANILA).date()


# ---------------------------------------------------------------- XP for one session


def session_xp(results, lessons_taught, previous_correct, config):
    """The base XP for a graded session, before any first-session doubling.

    results: the grading results (each concept with its "correct" count).
    previous_correct: {concept id: correct answers the last time that concept was graded}.
    Returns {"teaching", "seatwork", "improvement", "base"}.
    """
    teaching = config["XP_PER_LESSON"] * min(lessons_taught, config["XP_LESSONS_COUNTED"])
    correct = sum(concept["correct"] for concept in results["concepts"])
    extra = 0
    for concept in results["concepts"]:
        before = previous_correct.get(concept["concept_id"])
        if before is not None and concept["correct"] > before:
            extra += concept["correct"] - before  # fewer than before is simply 0, never negative
    seatwork = config["XP_PER_CORRECT_ANSWER"] * correct
    improvement = config["XP_PER_IMPROVEMENT"] * extra
    return {
        "teaching": teaching,
        "seatwork": seatwork,
        "improvement": improvement,
        "base": teaching + seatwork + improvement,
    }


# ---------------------------------------------------------------- account level


def xp_to_reach(level, config):
    """Total XP needed to reach a level. Level 1 needs 0; each level costs LEVEL_STEP_XP more."""
    steps = level - 1
    first, step = config["LEVEL_FIRST_XP"], config["LEVEL_STEP_XP"]
    return first * steps + step * steps * (steps - 1) // 2


def level_for(total_xp, config):
    level = 1
    while xp_to_reach(level + 1, config) <= total_xp:
        level += 1
    return level


def level_progress(total_xp, config):
    """The level and how far into it: {"level", "xp_into_level", "xp_for_next_level"}."""
    level = level_for(total_xp, config)
    start = xp_to_reach(level, config)
    return {
        "level": level,
        "xp_into_level": total_xp - start,
        "xp_for_next_level": xp_to_reach(level + 1, config) - start,
    }


# ---------------------------------------------------------------- Lino's growth


def lino_stage(has_finished_a_session, level, config):
    """Egg until the first finished session (the tutorial), then Duckling, Young, Adult Duck."""
    if not has_finished_a_session:
        return EGG
    if level >= config["ADULT_DUCK_LEVEL"]:
        return ADULT_DUCK
    if level >= config["YOUNG_DUCK_LEVEL"]:
        return YOUNG_DUCK
    return DUCKLING


# ---------------------------------------------------------------- the review ladder


def next_ladder_step(step, due_on, correct, out_of, confirmed_wrong_idea, today, config):
    """A concept's ladder step and next review day after Lino's seatwork on it.

    step: its current step (0 is the first, 1 day), or None if it was never graded before.
    due_on: the Manila day it was due for review (None if never graded before).
    correct, out_of: its seatwork score; out_of leaves out "unsure" answers.
    Returns (step, next review day).
    """
    ladder = config["REVIEW_LADDER_DAYS"]
    top = len(ladder) - 1

    if confirmed_wrong_idea:
        new_step = 0  # Lino believed something wrong: back to the first step
    elif out_of == 0:
        # Every answer "unsure": nothing to judge, so the same step and again tomorrow
        return (step or 0), today + timedelta(days=1)
    elif step is None:
        new_step = 0  # the first time a concept is graded, it starts on the first step
    elif due_on is not None and due_on > today:
        new_step = step  # extra practice before it was due never moves it up (DEC-029)
    elif correct / out_of >= config["REVIEW_PASS_SHARE"]:
        new_step = min(step + 1, top)
    else:
        new_step = max(step - 1, 0)

    return new_step, today + timedelta(days=ladder[new_step])


# ---------------------------------------------------------------- streaks


def next_streak(last_study_day, today, streak):
    """The streak after finishing a session today."""
    if last_study_day == today:
        return streak  # another session on the same day changes nothing
    if last_study_day == today - timedelta(days=1):
        return streak + 1
    return 1  # the first session ever, or after a missed day


def shown_streak(last_study_day, today, streak):
    """The streak to show now: 0 once a whole day has been missed (the best streak is kept)."""
    if last_study_day in (today, today - timedelta(days=1)):
        return streak
    return 0
