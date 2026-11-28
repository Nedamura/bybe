"""Tests for Mastery Points and ranks (DEC-029, step 5.5a)."""

from datetime import date, timedelta
from types import SimpleNamespace

import pytest
import test_progress_awards as awards
from test_progress_awards import DAY_1, session

from bybe.config import Config
from bybe.extensions import db
from bybe.models import ConceptProgress, User
from bybe.progress.mastery import concept_points, earned_rank, rank_summary, update_rank

# The same fixtures as the award tests: a fake grader, a settable clock, and four concepts
grader, clock, concept_ids = awards.grader, awards.clock, awards.concept_ids

CONFIG = {
    name: getattr(Config, name)
    for name in (
        "MASTERY_POINTS_BY_STEP",
        "SET_ASIDE_FROZEN_DAYS",
        "SET_ASIDE_FADE_DAYS",
        "RANK_DOWN_DAYS",
        "RANKS",
    )
}
TODAY = date(2026, 11, 28)


def memory(step, due_in_days=1, set_aside_days_ago=None, due_when_set_aside_in=1):
    """A stand-in for a concept's memory. due_* are days from today (or from the set-aside day)."""
    if set_aside_days_ago is None:
        return SimpleNamespace(
            step=step, next_review_on=TODAY + timedelta(days=due_in_days), set_aside_on=None
        )
    set_aside_on = TODAY - timedelta(days=set_aside_days_ago)
    return SimpleNamespace(
        step=step,
        next_review_on=set_aside_on + timedelta(days=due_when_set_aside_in),
        set_aside_on=set_aside_on,
    )


def points(memory):
    return concept_points(memory, TODAY, CONFIG)


# ---------------------------------------------------------------- Mastery Points per concept


def test_never_taught_is_zero():
    assert points(None) == 0


@pytest.mark.parametrize("step, expected", [(0, 1), (1, 2), (2, 4), (3, 6), (4, 10)])
def test_points_come_from_the_ladder_step(step, expected):
    assert points(memory(step)) == expected


def test_due_today_loses_nothing():
    assert points(memory(4, due_in_days=0)) == 10


def test_an_overdue_concept_loses_one_point_a_day():
    assert points(memory(4, due_in_days=-3)) == 7


def test_an_overdue_concept_never_drops_below_one():
    assert points(memory(4, due_in_days=-50)) == 1


def test_a_set_aside_concept_is_frozen_for_30_days():
    assert points(memory(4, set_aside_days_ago=30, due_when_set_aside_in=5)) == 10


def test_after_30_days_aside_it_loses_one_point_a_week():
    assert points(memory(4, set_aside_days_ago=36)) == 10  # 6 days into the fade
    assert points(memory(4, set_aside_days_ago=37)) == 9
    assert points(memory(4, set_aside_days_ago=44)) == 8
    assert points(memory(2, set_aside_days_ago=400)) == 1  # never below 1


def test_it_is_frozen_at_what_it_had_when_set_aside():
    # 2 days overdue when its module was paused: 10 - 2 = 8, kept while frozen
    assert points(memory(4, set_aside_days_ago=10, due_when_set_aside_in=-2)) == 8


# ---------------------------------------------------------------- ranks


@pytest.mark.parametrize(
    "total, rank",
    [(0, 0), (7, 0), (8, 1), (154, 9), (155, 10), (619, 18), (620, 19), (5000, 19)],
)
def test_the_rank_reached_by_a_total(total, rank):
    assert earned_rank(total, CONFIG) == rank


def student(rank_index=0, below_since=None):
    return SimpleNamespace(rank_index=rank_index, rank_below_since=below_since)


def test_ranking_up_is_immediate():
    user = student(rank_index=1)

    update_rank(user, 160, TODAY, CONFIG)

    assert (user.rank_index, user.rank_below_since) == (10, None)


def test_falling_below_starts_a_warning_without_dropping():
    user = student(rank_index=10)

    update_rank(user, 150, TODAY, CONFIG)

    assert (user.rank_index, user.rank_below_since) == (10, TODAY)
    summary = rank_summary(user, 150, CONFIG)
    assert summary["rank_warning"] == {"points_needed": 155, "drops_on": "2026-12-05"}


def test_six_days_below_keeps_the_rank():
    user = student(rank_index=10, below_since=TODAY - timedelta(days=6))

    update_rank(user, 150, TODAY, CONFIG)

    assert user.rank_index == 10


def test_seven_days_below_drops_one_tier_only():
    user = student(rank_index=10, below_since=TODAY - timedelta(days=7))

    update_rank(user, 50, TODAY, CONFIG)  # far below: still only one tier

    assert (user.rank_index, user.rank_below_since) == (9, TODAY)  # a new 7 days start


def test_dropping_to_the_earned_rank_ends_the_warning():
    user = student(rank_index=10, below_since=TODAY - timedelta(days=7))

    update_rank(user, 140, TODAY, CONFIG)  # Senior High School III (130) is earned

    assert (user.rank_index, user.rank_below_since) == (9, None)


def test_reviewing_back_above_the_rank_ends_the_warning():
    user = student(rank_index=10, below_since=TODAY - timedelta(days=5))

    update_rank(user, 155, TODAY, CONFIG)

    assert (user.rank_index, user.rank_below_since) == (10, None)


def test_the_top_rank_has_no_next_rank():
    summary = rank_summary(student(rank_index=19), 700, CONFIG)

    assert summary["rank"] == {"name": "Professor", "tier": 20, "points_needed": 620}
    assert summary["next_rank"] is None


# ---------------------------------------------------------------- in the app


def remember(client, concept_id, step, due_in_days):
    db.session.add(
        ConceptProgress(
            user_id=client.user.id,
            concept_id=concept_id,
            step=step,
            next_review_on=TODAY + timedelta(days=due_in_days),
            last_graded_on=TODAY - timedelta(days=3),
            times_graded=1,
            last_correct=2,
            last_out_of=3,
            open_needs={"wrong_ideas": []},
        )
    )
    db.session.commit()


def test_a_new_student_is_in_kindergarten(client, clock):
    mastery = client.get("/api/me").get_json()["progress"]["mastery"]

    assert mastery == {
        "mastery_points": 0,
        "rank": {"name": "Kindergarten", "tier": 1, "points_needed": 0},
        "next_rank": {"name": "Elementary I", "points_needed": 8},
        "rank_warning": None,
    }


def test_finishing_a_session_can_rank_up(client, grader, clock, concept_ids):
    remember(client, concept_ids[2], step=2, due_in_days=5)  # 4 points
    remember(client, concept_ids[3], step=1, due_in_days=2)  # 2 points

    progress = session(client, concept_ids, lessons=2)["progress"]  # 2 new concepts: 1 point each

    assert progress["rank"] == {
        "before": "Kindergarten",
        "after": "Elementary I",
        "ranked_up": True,
    }
    assert db.session.get(User, client.user.id).rank_index == 1


def test_a_session_that_does_not_rank_up_says_so(client, grader, clock, concept_ids):
    progress = session(client, concept_ids)["progress"]

    assert progress["rank"] == {
        "before": "Kindergarten",
        "after": "Kindergarten",
        "ranked_up": False,
    }


def test_opening_the_app_warns_then_drops_a_tier_after_a_week(client, clock):
    user = db.session.get(User, client.user.id)
    user.rank_index = 1  # Elementary I, but no Mastery Points now
    db.session.commit()

    first = client.get("/api/me").get_json()["progress"]["mastery"]
    clock.now = DAY_1 + timedelta(days=7)
    later = client.get("/api/me").get_json()["progress"]["mastery"]

    assert first["rank"]["name"] == "Elementary I"
    assert first["rank_warning"] == {"points_needed": 8, "drops_on": "2026-12-05"}
    assert later["rank"]["name"] == "Kindergarten"
    assert later["rank_warning"] is None
