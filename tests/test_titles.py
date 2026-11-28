"""Tests for titles per subject area (DEC-029, step 5.5b)."""

from datetime import date, timedelta

import pytest
import test_progress_awards as awards
from conftest import put_in_pool
from test_progress_awards import NOTES, session

from bybe.config import Config
from bybe.extensions import db
from bybe.models import Concept, ConceptProgress, StudyModule, Title
from bybe.progress.titles import level_for, title_name, titles_summary, update_titles

# The same fixtures as the award tests: a fake grader, a settable clock, and four concepts
grader, clock, concept_ids = awards.grader, awards.clock, awards.concept_ids

CONFIG = {
    name: getattr(Config, name)
    for name in (
        "MASTERY_POINTS_BY_STEP",
        "SET_ASIDE_FROZEN_DAYS",
        "SET_ASIDE_FADE_DAYS",
        "TITLE_LEVELS",
        "TITLE_RUSTY_DAYS",
        "TITLES_ON_PROFILE",
    )
}
TODAY = date(2026, 11, 28)  # DAY_1 in Manila


def area_module(user_id, area, concepts, in_pool=True):
    """A module of `concepts` concepts in a subject area; returns its concepts."""
    module = StudyModule(user_id=user_id, title=f"{area} notes", content=NOTES, subject_area=area)
    for position in range(1, concepts + 1):
        module.concepts.append(Concept(position=position, title=f"Topic {position}", content=NOTES))
    db.session.add(module)
    db.session.commit()
    if in_pool:
        put_in_pool(module)
    return module.concepts


def learn(user_id, concepts, step=4, due_in_days=10, last_graded_days_ago=3):
    """Give Lino a memory of each concept: 10 MP each at the top step, not due yet."""
    for concept in concepts:
        db.session.add(
            ConceptProgress(
                user_id=user_id,
                concept_id=concept.id,
                step=step,
                next_review_on=TODAY + timedelta(days=due_in_days),
                last_graded_on=TODAY - timedelta(days=last_graded_days_ago),
                times_graded=4,
                last_correct=3,
                last_out_of=3,
                open_needs={"wrong_ideas": []},
            )
        )
    db.session.commit()


def make_due(concepts, overdue_days):
    for concept in concepts:
        memory = db.session.scalar(
            db.select(ConceptProgress).where(ConceptProgress.concept_id == concept.id)
        )
        memory.next_review_on = TODAY - timedelta(days=overdue_days)
    db.session.commit()


def titles(user_id, day=TODAY):
    moments = update_titles(user_id, day, CONFIG)
    db.session.commit()
    return moments


# ---------------------------------------------------------------- names and levels


@pytest.mark.parametrize(
    "points, level", [(0, None), (154, None), (155, 0), (259, 0), (260, 1), (410, 2), (900, 3)]
)
def test_title_levels_use_the_rank_thresholds(points, level):
    assert level_for(points, CONFIG) == level


def test_title_names():
    assert title_name(0, "Databases", CONFIG) == "Undergraduate in Databases"
    assert title_name(1, "Networking", CONFIG) == "Master's in Networking"
    assert title_name(2, "Programming", CONFIG) == "Doctorate in Programming"
    assert title_name(3, "Cybersecurity", CONFIG) == "Professor of Cybersecurity"


# ---------------------------------------------------------------- earning and upgrading


def test_no_title_below_undergraduate(client):
    learn(client.user.id, area_module(client.user.id, "Databases", 15))  # 150 MP

    assert titles(client.user.id) == []
    summary = titles_summary(client.user.id, TODAY, CONFIG)
    assert summary["shown"] == []
    assert summary["next_title"] == {
        "subject_area": "Databases",
        "mastery_points": 150,
        "points_needed": 155,
        "title": "Undergraduate in Databases",
    }


def test_a_first_title_needs_the_areas_points_across_modules(client):
    learn(client.user.id, area_module(client.user.id, "Databases", 10))
    learn(client.user.id, area_module(client.user.id, "Databases", 6))  # 160 MP in Databases

    assert titles(client.user.id) == [{"title": "Undergraduate in Databases", "event": "new"}]


def test_areas_are_counted_separately(client):
    learn(client.user.id, area_module(client.user.id, "Databases", 10))
    learn(client.user.id, area_module(client.user.id, "Networking", 10))  # 100 MP each

    assert titles(client.user.id) == []


def test_a_higher_level_upgrades_the_title(client):
    first = area_module(client.user.id, "Databases", 16)
    learn(client.user.id, first)
    titles(client.user.id)
    learn(client.user.id, area_module(client.user.id, "Databases", 10))  # 260 MP

    assert titles(client.user.id) == [{"title": "Master's in Databases", "event": "upgraded"}]
    assert db.session.scalar(db.select(Title)).level == 1


def test_earning_the_same_title_again_is_not_a_new_moment(client):
    learn(client.user.id, area_module(client.user.id, "Databases", 16))
    titles(client.user.id)

    assert titles(client.user.id) == []


# ---------------------------------------------------------------- rusty, never lost


def test_falling_below_warns_first(client):
    concepts = area_module(client.user.id, "Databases", 16)
    learn(client.user.id, concepts)
    titles(client.user.id)
    make_due(concepts, overdue_days=2)  # 16 x 8 = 128 MP

    titles(client.user.id)

    shown = titles_summary(client.user.id, TODAY, CONFIG)["shown"]
    assert shown == [
        {
            "title": "Undergraduate in Databases",
            "subject_area": "Databases",
            "level": "Undergraduate",
            "mastery_points": 128,
            "rusty": False,
            "rusts_on": "2026-12-05",
            "hint": "Review 16 Databases concepts to polish it!",
        }
    ]


def test_seven_days_below_makes_it_rusty_but_keeps_it(client):
    concepts = area_module(client.user.id, "Databases", 16)
    learn(client.user.id, concepts)
    titles(client.user.id)
    make_due(concepts, overdue_days=2)
    titles(client.user.id)

    titles(client.user.id, TODAY + timedelta(days=7))

    item = titles_summary(client.user.id, TODAY + timedelta(days=7), CONFIG)["shown"][0]
    assert (item["title"], item["rusty"], item["rusts_on"]) == (
        "Undergraduate in Databases",
        True,
        None,
    )


def test_back_at_its_level_polishes_it(client):
    concepts = area_module(client.user.id, "Databases", 16)
    learn(client.user.id, concepts)
    titles(client.user.id)
    make_due(concepts, overdue_days=2)
    titles(client.user.id)
    titles(client.user.id, TODAY + timedelta(days=7))  # rusty
    make_due(concepts, overdue_days=-10)  # reviewed: due again on 8 December, after the check

    moments = titles(client.user.id, TODAY + timedelta(days=7))

    assert moments == [{"title": "Undergraduate in Databases", "event": "polished"}]
    item = titles_summary(client.user.id, TODAY, CONFIG)["shown"][0]
    assert (item["rusty"], item["hint"]) == (False, None)


def test_a_paused_areas_hint_asks_to_return_it(client):
    concepts = area_module(client.user.id, "Databases", 16)
    learn(client.user.id, concepts)
    titles(client.user.id)
    for memory in db.session.scalars(db.select(ConceptProgress)):
        memory.set_aside_on = TODAY - timedelta(days=60)  # paused long ago: fading
    db.session.commit()

    titles(client.user.id)

    item = titles_summary(client.user.id, TODAY, CONFIG)["shown"][0]
    assert item["hint"] == "Return your Databases modules to the Active Pool to polish it!"


# ---------------------------------------------------------------- the profile


def test_the_profile_shows_the_top_three_titles(client):
    user_id = client.user.id
    learn(user_id, area_module(user_id, "Databases", 26))  # 260: Master's
    learn(user_id, area_module(user_id, "Networking", 17), last_graded_days_ago=1)  # 170
    learn(user_id, area_module(user_id, "Programming", 17), last_graded_days_ago=5)  # 170
    learn(user_id, area_module(user_id, "Cybersecurity", 16))  # 160
    titles(user_id)

    summary = titles_summary(user_id, TODAY, CONFIG)

    assert [item["title"] for item in summary["shown"]] == [
        "Master's in Databases",  # the highest level first
        "Undergraduate in Networking",  # same MP as Programming, but studied more recently
        "Undergraduate in Programming",
    ]
    assert len(summary["all"]) == 4
    assert summary["next_title"] is None


def test_a_polished_title_comes_before_a_rusty_one_of_the_same_level(client):
    user_id = client.user.id
    rusty = area_module(user_id, "Databases", 20)
    learn(user_id, rusty)  # 200
    learn(user_id, area_module(user_id, "Networking", 16))  # 160
    titles(user_id)
    make_due(rusty, overdue_days=3)  # 20 x 7 = 140
    titles(user_id)
    titles(user_id, TODAY + timedelta(days=7))

    shown = titles_summary(user_id, TODAY + timedelta(days=7), CONFIG)["shown"]

    assert [(item["title"], item["rusty"]) for item in shown] == [
        ("Undergraduate in Networking", False),
        ("Undergraduate in Databases", True),
    ]


def test_titles_are_on_the_account(client, clock):
    learn(client.user.id, area_module(client.user.id, "Databases", 16))

    progress = client.get("/api/me").get_json()["progress"]

    assert [item["title"] for item in progress["titles"]["shown"]] == ["Undergraduate in Databases"]


def test_a_session_can_earn_a_title(client, grader, clock, concept_ids):
    # The fixture's module is in General Computing too: 150 + 2 = 152 MP there before the session
    learn(client.user.id, area_module(client.user.id, "General Computing", 15))
    learn(client.user.id, area_module(client.user.id, "General Computing", 1), step=1)

    progress = session(client, concept_ids, lessons=3)["progress"]  # 3 new concepts: +3 = 155

    assert progress["titles"] == [{"title": "Undergraduate in General Computing", "event": "new"}]


def test_a_session_without_title_moments(client, grader, clock, concept_ids):
    assert session(client, concept_ids)["progress"]["titles"] == []


def test_each_students_titles_are_their_own(app, client, clock):
    learn(client.user.id, area_module(client.user.id, "Databases", 16))
    titles(client.user.id)
    other = awards.sign_up_and_in(app, "other")

    assert other.get("/api/me").get_json()["progress"]["titles"]["shown"] == []
