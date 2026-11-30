"""Tests for awarding progress when a session is finished (DEC-029, step 5.2).

Gemini is replaced by fakes, and the clock is set by each test, so "today", "tomorrow", and
"after a missed day" can be checked.
"""

from datetime import datetime

import pytest
from conftest import put_in_pool, sign_up_and_in
from test_sessions import (
    FakeListener,
    FakeQuestionWriter,
    finish,
    heard,
    start,
    teach,
)

from bybe.ai.exceptions import AIServiceUnavailable
from bybe.ai.gemini_seatwork import GradeAnswer, Verdict
from bybe.extensions import db
from bybe.lessons import teaching
from bybe.lessons.teaching import LessonServices
from bybe.models import Concept, ConceptProgress, StudyModule, TeachingSession, User, XPAward
from bybe.progress.awards import award_session
from bybe.routes import auth
from bybe.routes import pool as pool_routes
from bybe.routes import sessions as sessions_routes

NOTES = (
    "A stack is a collection where the last item added is the first one removed.\n"
    "Push adds an item to the top of the stack.\n"
    "Pop removes the item at the top of the stack.\n"
    "Peek looks at the top item without removing it."
)

# Manila is UTC+8: 02:00 UTC is 10 am in Manila
DAY_1 = datetime(2026, 11, 28, 2, 0)
DAY_1_LATER = datetime(2026, 11, 28, 9, 0)
DAY_2 = datetime(2026, 11, 29, 2, 0)
DAY_4 = datetime(2026, 12, 1, 2, 0)


class CountingGrader:
    """Grades the first `correct` questions as correct (with words from the explanation)."""

    def __init__(self, correct=2):
        self.correct = correct
        self.error = None

    def grade(self, concepts):
        if self.error:
            raise self.error
        ids = [question_id for concept in concepts for question_id, _, _ in concept.questions]
        verdicts = [
            Verdict(
                question_id=question_id,
                verdict="correct" if n < self.correct else "not_taught",
                student_quote="pile of plates" if n < self.correct else "",
                lino_answer="",
            )
            for n, question_id in enumerate(ids)
        ]
        return GradeAnswer(verdicts=verdicts, lino_summary="Plates!")


@pytest.fixture
def grader(app):
    grader = CountingGrader()
    app.extensions["lesson_services"] = LessonServices(
        FakeListener(heard(wrong_ideas=[])), FakeQuestionWriter(), grader
    )
    return grader


@pytest.fixture
def clock(monkeypatch):
    """Set the time the app thinks it is: clock.now = datetime(...) (UTC)."""

    class Clock:
        now = DAY_1

    clock = Clock()
    monkeypatch.setattr(teaching, "utc_now", lambda: clock.now)
    monkeypatch.setattr(auth, "utc_now", lambda: clock.now)
    monkeypatch.setattr(pool_routes, "utc_now", lambda: clock.now)
    monkeypatch.setattr(sessions_routes, "utc_now", lambda: clock.now)
    return clock


@pytest.fixture
def concept_ids(client):
    module = StudyModule(user_id=client.user.id, title="Data structures", content=NOTES)
    for position, title in enumerate(["Stacks", "Queues", "Lists", "Trees"], start=1):
        module.concepts.append(Concept(position=position, title=title, content=NOTES))
    db.session.add(module)
    db.session.commit()
    put_in_pool(module)  # teaching happens only in the Active Pool
    return [concept.id for concept in module.concepts]


def session(client, concept_ids, lessons=1):
    """Start a session, teach `lessons` lessons on different concepts, finish, return the reply."""
    session_id = start(client)
    for concept_id in concept_ids[:lessons]:
        assert teach(client, session_id, concept_id).status_code == 201
    response = finish(client, session_id)
    assert response.status_code == 200
    return response.get_json()


def me(client):
    return db.session.get(User, client.user.id)


# ---------------------------------------------------------------- the first session


def test_the_first_session_of_the_day_earns_double_xp(client, grader, clock, concept_ids):
    progress = session(client, concept_ids)["progress"]

    # 1 lesson (10) + 2 correct answers (20) = 30 base, doubled
    assert progress["xp"] == {
        "teaching": 10,
        "seatwork": 20,
        "improvement": 0,
        "base": 30,
        "doubled": True,
        "awarded": 60,
    }
    assert progress["total_xp"] == 60
    assert me(client).total_xp == 60


def test_the_first_finished_session_hatches_lino(client, grader, clock, concept_ids):
    progress = session(client, concept_ids)["progress"]

    assert progress["lino"] == {"before": "egg", "after": "duckling", "grew": True}
    assert progress["streak"] == {"days": 1, "best": 1, "counted_today": True}
    assert progress["level"] == {"before": 1, "after": 1, "leveled_up": False}


# ---------------------------------------------------------------- days and streaks


def test_a_second_session_the_same_day_is_not_doubled(client, grader, clock, concept_ids):
    session(client, concept_ids)
    clock.now = DAY_1_LATER

    progress = session(client, concept_ids)["progress"]

    assert progress["xp"]["doubled"] is False
    assert progress["xp"]["awarded"] == progress["xp"]["base"]
    assert progress["streak"]["days"] == 1
    # The streak went up with the first session, not this one: no streak moment
    assert progress["streak"]["counted_today"] is False
    assert progress["lino"]["grew"] is False


def test_the_next_day_is_doubled_again_and_the_streak_grows(client, grader, clock, concept_ids):
    session(client, concept_ids)
    clock.now = DAY_2

    progress = session(client, concept_ids)["progress"]

    assert progress["xp"]["doubled"] is True
    assert progress["streak"] == {"days": 2, "best": 2, "counted_today": True}


def test_a_missed_day_restarts_the_streak_but_keeps_the_best(client, grader, clock, concept_ids):
    session(client, concept_ids)
    clock.now = DAY_2
    session(client, concept_ids)
    clock.now = DAY_4  # day 3 missed

    progress = session(client, concept_ids)["progress"]

    assert progress["streak"] == {"days": 1, "best": 2, "counted_today": True}
    assert me(client).best_streak == 2


# ---------------------------------------------------------------- XP details


def test_teaching_xp_counts_at_most_three_lessons(client, grader, clock, concept_ids):
    grader.correct = 0

    progress = session(client, concept_ids, lessons=4)["progress"]

    assert progress["xp"]["teaching"] == 30


def test_more_correct_answers_than_last_time_earn_improvement_xp(
    client, grader, clock, concept_ids
):
    grader.correct = 1
    session(client, concept_ids)
    grader.correct = 3

    progress = session(client, concept_ids)["progress"]

    assert progress["xp"]["improvement"] == 10  # 2 more correct than last time, 5 each


def test_fewer_correct_answers_than_last_time_cost_nothing(client, grader, clock, concept_ids):
    grader.correct = 3
    session(client, concept_ids)
    grader.correct = 0

    progress = session(client, concept_ids)["progress"]

    assert progress["xp"]["improvement"] == 0
    assert progress["xp"]["awarded"] == 10  # teaching XP only, never negative
    assert progress["total_xp"] > 0


# ---------------------------------------------------------------- level-ups and growth


def test_passing_a_level_threshold_is_a_level_up(client, grader, clock, concept_ids):
    me(client).total_xp = 240
    db.session.commit()

    progress = session(client, concept_ids)["progress"]

    assert progress["level"] == {"before": 1, "after": 2, "leveled_up": True}


def test_lino_becomes_a_young_duck_at_level_5(client, grader, clock, concept_ids):
    session(client, concept_ids)  # hatched
    me(client).total_xp = 1350
    db.session.commit()
    clock.now = DAY_2

    progress = session(client, concept_ids)["progress"]

    assert progress["level"]["after"] == 5
    assert progress["lino"] == {"before": "duckling", "after": "young_duck", "grew": True}


# ---------------------------------------------------------------- saving


def test_finishing_again_does_not_award_twice(client, grader, clock, concept_ids):
    session_id = start(client)
    teach(client, session_id, concept_ids[0])
    first = finish(client, session_id).get_json()

    again = finish(client, session_id).get_json()

    assert again["progress"] == first["progress"]
    assert db.session.scalar(db.select(db.func.count()).select_from(XPAward)) == 1
    assert me(client).total_xp == 60


def test_a_failed_grading_awards_nothing(client, grader, clock, concept_ids):
    grader.error = AIServiceUnavailable("Every model was busy.")
    session_id = start(client)
    teach(client, session_id, concept_ids[0])

    assert finish(client, session_id).status_code == 503

    assert me(client).total_xp == 0
    assert db.session.scalars(db.select(XPAward)).all() == []


def test_a_session_without_an_owner_earns_nothing(app):
    ownerless = TeachingSession()
    db.session.add(ownerless)
    db.session.commit()

    assert award_session(ownerless, {"concepts": []}, app.config, DAY_1) is None


# ---------------------------------------------------------------- the profile


def test_the_account_shows_its_progress(client, grader, clock, concept_ids):
    session(client, concept_ids)

    progress = client.get("/api/me").get_json()["progress"]

    assert progress == {
        "total_xp": 60,
        "level": {"level": 1, "xp_into_level": 60, "xp_for_next_level": 250},
        "lino_stage": "duckling",
        "streak": {"days": 1, "best": 1},
        "mastery": {
            "mastery_points": 1,  # one concept on the first ladder step
            "rank": {"name": "Kindergarten", "tier": 1, "points_needed": 0},
            "next_rank": {"name": "Elementary I", "points_needed": 8},
            "rank_warning": None,
        },
        "titles": {
            "shown": [],
            "all": [],
            "next_title": {
                "subject_area": "General Computing",
                "mastery_points": 1,
                "points_needed": 155,
                "title": "Undergraduate in General Computing",
            },
        },
    }


def test_a_new_account_starts_as_an_egg(client, clock):
    progress = client.get("/api/me").get_json()["progress"]

    assert progress["lino_stage"] == "egg"
    assert progress["total_xp"] == 0
    assert progress["streak"] == {"days": 0, "best": 0}


def test_the_shown_streak_drops_to_zero_after_a_missed_day(client, grader, clock, concept_ids):
    session(client, concept_ids)
    clock.now = DAY_4

    streak = client.get("/api/me").get_json()["progress"]["streak"]

    assert streak == {"days": 0, "best": 1}


# ---------------------------------------------------------------- MySQL


@pytest.mark.mysql
def test_progress_is_saved_with_the_results_in_mysql(mysql_app, monkeypatch):
    monkeypatch.setattr(teaching, "utc_now", lambda: DAY_1)
    mysql_app.extensions["lesson_services"] = LessonServices(
        FakeListener(heard(wrong_ideas=[])), FakeQuestionWriter(), CountingGrader()
    )
    client = sign_up_and_in(mysql_app, "tester")
    module = StudyModule(user_id=client.user.id, title="Data structures", content=NOTES)
    module.concepts.append(Concept(position=1, title="Stacks", content=NOTES))
    db.session.add(module)
    db.session.commit()
    put_in_pool(module)

    progress = session(client, [module.concepts[0].id])["progress"]

    assert progress["xp"]["awarded"] == 60
    db.session.expire_all()
    user = db.session.get(User, client.user.id)
    assert (user.total_xp, user.streak, str(user.last_study_day)) == (60, 1, "2026-11-28")
    # Lino's memory, saved in the same commit
    memory = db.session.scalar(db.select(ConceptProgress))
    assert (memory.user_id, memory.step, str(memory.next_review_on)) == (user.id, 0, "2026-11-29")
