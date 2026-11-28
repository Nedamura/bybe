"""Tests for the progression rules: XP, the account level, Lino's growth, streaks (DEC-029, 5.2)."""

from datetime import date, datetime

import pytest

from bybe.config import Config
from bybe.progress.rules import (
    ADULT_DUCK,
    DUCKLING,
    EGG,
    YOUNG_DUCK,
    level_for,
    level_progress,
    lino_stage,
    manila_day,
    next_streak,
    session_xp,
    shown_streak,
    xp_to_reach,
)

CONFIG = {name: getattr(Config, name) for name in dir(Config) if name.isupper()}


def results(*correct_by_concept):
    return {
        "concepts": [
            {"concept_id": concept_id, "correct": correct}
            for concept_id, correct in enumerate(correct_by_concept, start=1)
        ]
    }


# ---------------------------------------------------------------- XP for one session


def test_a_normal_session_earns_about_75_base_xp():
    # 3 lessons, 4 of 6 correct, one more correct than last time on concept 1
    xp = session_xp(results(2, 1, 1), lessons_taught=3, previous_correct={1: 1}, config=CONFIG)

    assert xp == {"teaching": 30, "seatwork": 40, "improvement": 5, "base": 75}


def test_teaching_xp_counts_at_most_three_lessons():
    xp = session_xp(results(0), lessons_taught=5, previous_correct={}, config=CONFIG)

    assert xp["teaching"] == 30


def test_a_weak_session_still_earns_teaching_xp():
    xp = session_xp(results(0, 0), lessons_taught=2, previous_correct={}, config=CONFIG)

    assert xp == {"teaching": 20, "seatwork": 0, "improvement": 0, "base": 20}


def test_improvement_never_goes_negative_and_needs_an_earlier_grading():
    # concept 1: 1 now vs 3 before (fewer: 0); concept 2: 2 now vs 0 before (+2); concept 3: new
    xp = session_xp(
        results(1, 2, 2), lessons_taught=3, previous_correct={1: 3, 2: 0}, config=CONFIG
    )

    assert xp["improvement"] == 10


# ---------------------------------------------------------------- account level


@pytest.mark.parametrize(
    "level, total", [(1, 0), (2, 250), (3, 560), (4, 930), (5, 1360), (10, 4410), (20, 15010)]
)
def test_xp_needed_for_each_level(level, total):
    assert xp_to_reach(level, CONFIG) == total


@pytest.mark.parametrize(
    "total_xp, level",
    [(0, 1), (249, 1), (250, 2), (559, 2), (560, 3), (1359, 4), (1360, 5), (4410, 10)],
)
def test_level_for_total_xp(total_xp, level):
    assert level_for(total_xp, CONFIG) == level


def test_level_progress_shows_how_far_into_the_level():
    assert level_progress(700, CONFIG) == {
        "level": 3,
        "xp_into_level": 140,
        "xp_for_next_level": 370,
    }


# ---------------------------------------------------------------- Lino's growth


@pytest.mark.parametrize(
    "finished, level, stage",
    [
        (False, 1, EGG),
        (True, 1, DUCKLING),
        (True, 4, DUCKLING),
        (True, 5, YOUNG_DUCK),
        (True, 9, YOUNG_DUCK),
        (True, 10, ADULT_DUCK),
        (True, 30, ADULT_DUCK),
    ],
)
def test_linos_stage(finished, level, stage):
    assert lino_stage(finished, level, CONFIG) == stage


# ---------------------------------------------------------------- days and streaks


@pytest.mark.parametrize(
    "utc_time, day",
    [
        (datetime(2026, 11, 28, 15, 59), date(2026, 11, 28)),  # 11:59 pm in Manila
        (datetime(2026, 11, 28, 16, 0), date(2026, 11, 29)),  # midnight in Manila
        (datetime(2026, 11, 28, 2, 0), date(2026, 11, 28)),  # 10 am in Manila
    ],
)
def test_days_are_calendar_days_in_manila(utc_time, day):
    assert manila_day(utc_time) == day


TODAY = date(2026, 11, 28)


@pytest.mark.parametrize(
    "last_day, streak, expected",
    [
        (None, 0, 1),  # the first session ever
        (TODAY, 3, 3),  # another session today
        (date(2026, 11, 27), 3, 4),  # yesterday
        (date(2026, 11, 25), 7, 1),  # after missed days
    ],
    ids=["first-ever", "same-day", "next-day", "missed-days"],
)
def test_next_streak(last_day, streak, expected):
    assert next_streak(last_day, TODAY, streak) == expected


@pytest.mark.parametrize(
    "last_day, shown", [(TODAY, 4), (date(2026, 11, 27), 4), (date(2026, 11, 26), 0), (None, 0)]
)
def test_the_shown_streak_is_zero_once_a_whole_day_is_missed(last_day, shown):
    assert shown_streak(last_day, TODAY, 4) == shown
