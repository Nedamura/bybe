"""Phase 5 test pass: progression boundaries, the non-punitive principles, and transactions.

The principles are DEC-029 item 1 (confirming DEC-008). Each section names the principle it checks.
Many single rules are tested next to their code; these tests check the promises across the app.
"""

import threading
import time
from datetime import datetime, timedelta

import pytest
import test_progress_awards as awards
from conftest import TEST_PASSWORD, put_in_pool, sign_up_and_in
from test_progress_awards import DAY_1, DAY_2, NOTES, CountingGrader, me, session
from test_sessions import FakeListener, FakeQuestionWriter, finish, heard, start, teach

from bybe.ai.exceptions import AIServiceUnavailable
from bybe.ai.gemini_seatwork import GradeAnswer, Verdict
from bybe.extensions import db
from bybe.lessons import teaching
from bybe.lessons.teaching import LessonServices
from bybe.models import (
    Concept,
    ConceptProgress,
    StudyModule,
    TeachingSession,
    Title,
    User,
    XPAward,
)

# The same fixtures as the award tests: a fake grader, a settable clock, and four concepts
grader, clock, concept_ids = awards.grader, awards.clock, awards.concept_ids


class UnsureGrader(CountingGrader):
    """Says every answer is wrong, but listening found no mistake: the checks disagree, so every
    answer becomes "unsure" (DEC-028) and nothing can be judged."""

    def grade(self, concepts):
        ids = [question_id for concept in concepts for question_id, _, _ in concept.questions]
        verdicts = [
            Verdict(
                question_id=question_id,
                verdict="wrong",
                student_quote="pile of plates",
                lino_answer="",
            )
            for question_id in ids
        ]
        return GradeAnswer(verdicts=verdicts, lino_summary="Hmm!")


def memory_of(client, concept_id):
    db.session.expire_all()
    return db.session.scalar(
        db.select(ConceptProgress).where(
            ConceptProgress.user_id == client.user.id, ConceptProgress.concept_id == concept_id
        )
    )


def module_of(concept_ids):
    return db.session.get(Concept, concept_ids[0]).study_module_id


# ---------------------------------------------------------------- boundaries


def test_manila_midnight_starts_a_new_study_day(client, grader, clock, concept_ids):
    clock.now = datetime(2026, 11, 28, 15, 59)  # 11:59 pm in Manila
    session(client, concept_ids)
    clock.now = datetime(2026, 11, 28, 16, 0)  # midnight in Manila: the next day

    progress = session(client, concept_ids)["progress"]

    assert progress["xp"]["doubled"] is True  # the new day's first session
    assert progress["streak"] == {"days": 2, "best": 2, "counted_today": True}
    assert str(memory_of(client, concept_ids[0]).last_graded_on) == "2026-11-29"


def test_a_concept_due_at_midnight_is_planned_that_day(client, grader, clock, concept_ids):
    clock.now = datetime(2026, 11, 28, 15, 59)
    session(client, concept_ids)  # due on 29 November (Manila)
    clock.now = datetime(2026, 11, 28, 16, 0)

    lessons = client.post("/api/sessions/plan").get_json()["lessons"]

    assert (lessons[0]["concept_id"], lessons[0]["reason"]) == (concept_ids[0], "review")


# ---------------------------------------------------------------- 1. never block studying


def test_a_full_session_never_stops_the_next_one(client, grader, clock, concept_ids):
    full = start(client)
    for _ in range(4):  # LESSON_MAX_MESSAGES about one concept
        teach(client, full, concept_ids[0])
    assert teach(client, full, concept_ids[0]).status_code == 409  # this conversation is full

    fresh = start(client)

    assert teach(client, fresh, concept_ids[0]).status_code == 201


def test_a_rank_warning_or_catching_up_never_blocks_a_session(client, grader, clock, concept_ids):
    user = me(client)
    user.rank_index = 5  # far above what the student's points earn: a warning
    db.session.commit()
    assert client.get("/api/me").get_json()["progress"]["mastery"]["rank_warning"] is not None

    assert session(client, concept_ids)["progress"]["xp"]["awarded"] > 0


def test_many_sessions_a_day_all_earn_xp(client, grader, clock, concept_ids):
    awarded = [session(client, concept_ids)["progress"]["xp"]["awarded"] for _ in range(4)]

    assert all(xp > 0 for xp in awarded)  # no daily cap, only the first session is doubled


# ---------------------------------------------------------------- 2. earned things are kept


def test_a_bad_session_takes_nothing_away(client, grader, clock, concept_ids):
    grader.correct = 3
    session(client, concept_ids)
    clock.now = DAY_2
    session(client, concept_ids)
    before = me(client)
    kept = (before.total_xp, before.best_streak, before.rank_index)
    grader.correct = 0  # a bad session the next day
    clock.now = DAY_2 + timedelta(days=1)

    progress = session(client, concept_ids)["progress"]

    after = me(client)
    assert after.total_xp > kept[0]  # teaching still earned XP (principle 5)
    assert after.best_streak >= kept[1]
    assert after.rank_index >= kept[2]
    assert progress["lino"]["after"] == "duckling"  # Lino never shrinks


def test_titles_are_never_deleted(client, clock):
    db.session.add(
        Title(user_id=client.user.id, subject_area="Databases", level=0, earned_on=DAY_1)
    )
    db.session.commit()  # earned once, with no Mastery Points left at all

    for days in (0, 7, 60):
        clock.now = DAY_1 + timedelta(days=days)
        client.get("/api/me")

    titles = client.get("/api/me").get_json()["progress"]["titles"]["all"]
    assert [(item["title"], item["rusty"]) for item in titles] == [
        ("Undergraduate in Databases", True)
    ]


# ---------------------------------------------------------------- 3. mistakes become learning


def test_a_wrong_idea_brings_the_concept_back_sooner_without_costing_xp(
    app, client, grader, clock, concept_ids
):
    session(client, concept_ids)
    clock.now = DAY_2
    session(client, concept_ids)  # up to the 3-day step
    app.extensions["lesson_services"].listener.answer = heard()  # Lino believes a wrong idea
    clock.now = DAY_2 + timedelta(days=3)

    progress = session(client, concept_ids)["progress"]

    assert memory_of(client, concept_ids[0]).step == 0  # back tomorrow, as a review
    assert progress["xp"]["awarded"] > 0


def test_a_bad_score_never_lowers_the_rank_that_day(client, grader, clock, concept_ids):
    user = me(client)
    user.rank_index = 1  # Elementary I
    db.session.commit()
    grader.correct = 0

    progress = session(client, concept_ids)["progress"]

    assert progress["rank"] == {
        "before": "Elementary I",
        "after": "Elementary I",
        "ranked_up": False,
    }


# ---------------------------------------------------------------- 4. honest, never accusing


def test_answers_that_cannot_be_judged_do_not_count(app, client, clock, concept_ids):
    app.extensions["lesson_services"] = LessonServices(
        FakeListener(heard(wrong_ideas=[])), FakeQuestionWriter(), UnsureGrader()
    )

    reply = session(client, concept_ids)

    assert reply["results"]["score"] == {"correct": 0, "out_of": 0}
    assert reply["progress"]["xp"]["teaching"] == 10  # the lesson still counts
    memory = memory_of(client, concept_ids[0])
    assert (memory.step, str(memory.next_review_on)) == (0, "2026-11-29")  # asked again tomorrow


# ---------------------------------------------------------------- 5 and 6. effort counts; Gemini's
# failures are never the student's problem


def test_when_grading_fails_nothing_is_lost_and_finishing_later_works(
    client, grader, clock, concept_ids
):
    session_id = start(client)
    teach(client, session_id, concept_ids[0])
    grader.error = AIServiceUnavailable("Every model was busy.")

    assert finish(client, session_id).status_code == 503
    assert len(db.session.get(TeachingSession, session_id).attempts) == 1  # the lesson is kept

    grader.error = None
    response = finish(client, session_id)

    assert response.status_code == 200
    assert response.get_json()["progress"]["xp"]["awarded"] == 60


# ---------------------------------------------------------------- 8. a friendly next step


def test_every_refusal_comes_with_a_friendly_message(app, client, grader, clock, concept_ids):
    replies = []
    for n in range(3):  # three more modules: the pool (with Data structures) is then full
        module = StudyModule(user_id=client.user.id, title=f"Extra {n}", content=NOTES)
        db.session.add(module)
        db.session.commit()
        replies.append(client.post("/api/pool", json={"module_id": module.id}))
    pool_full = replies[-1]
    full = start(client)
    for _ in range(4):  # LESSON_MAX_MESSAGES about one concept
        teach(client, full, concept_ids[0])
    conversation_full = teach(client, full, concept_ids[0])
    module_url = f"/api/modules/{module_of(concept_ids)}/concepts/{concept_ids[0]}"
    module_in_pool = client.patch(module_url, json={"included": False})
    bad_choice = client.post(
        "/api/sessions", json={"module_id": module_of(concept_ids), "concept_ids": []}
    )
    no_lessons = finish(client, start(client))
    grader.error = AIServiceUnavailable("Every model was busy.")
    lino_nap = finish(client, full)
    client.delete(f"/api/pool/{module_of(concept_ids)}")
    not_in_pool = teach(client, start(client), concept_ids[0])

    for response, code in [
        (pool_full, "POOL_FULL"),
        (conversation_full, "CONVERSATION_FULL"),
        (module_in_pool, "MODULE_IN_POOL"),
        (bad_choice, "BAD_CHOICE"),
        (no_lessons, "NO_LESSONS"),
        (lino_nap, "LINO_UNAVAILABLE"),
        (not_in_pool, "NOT_IN_POOL"),
    ]:
        body = response.get_json()
        assert body["error_code"] == code
        message = body["error"].lower()
        assert len(message) > 20  # a real sentence, not just a code
        assert not any(word in message for word in ("invalid", "illegal", "forbidden", "failed"))


def test_a_rank_warning_says_when_and_how_many_points(client, clock):
    user = me(client)
    user.rank_index = 1
    db.session.commit()

    warning = client.get("/api/me").get_json()["progress"]["mastery"]["rank_warning"]

    assert warning == {"points_needed": 8, "drops_on": "2026-12-05"}


# ---------------------------------------------------------------- transactions


def failing(*args, **kwargs):
    raise RuntimeError("Something broke while saving.")


@pytest.mark.parametrize("step", ["remember_session", "mastery_at_finish"])
def test_finishing_saves_everything_or_nothing(
    client, grader, clock, concept_ids, monkeypatch, step
):
    session_id = start(client)
    teach(client, session_id, concept_ids[0])
    monkeypatch.setattr(teaching, step, failing)

    with pytest.raises(RuntimeError):
        finish(client, session_id)
    db.session.rollback()  # what the end of a real request does

    teaching_session = db.session.get(TeachingSession, session_id)
    assert (teaching_session.finished_at, teaching_session.results) == (None, None)
    assert db.session.scalars(db.select(XPAward)).all() == []
    assert db.session.scalars(db.select(ConceptProgress)).all() == []
    assert (me(client).total_xp, me(client).streak) == (0, 0)


def mysql_student(mysql_app, grader):
    """A signed-in student on MySQL with one module of one concept in the pool."""
    mysql_app.extensions["lesson_services"] = LessonServices(
        FakeListener(heard(wrong_ideas=[])), FakeQuestionWriter(), grader
    )
    client = sign_up_and_in(mysql_app, "tester")
    module = StudyModule(user_id=client.user.id, title="Data structures", content=NOTES)
    module.concepts.append(Concept(position=1, title="Stacks", content=NOTES))
    db.session.add(module)
    db.session.commit()
    put_in_pool(module)
    return client, module.concepts[0].id


@pytest.mark.mysql
def test_finishing_saves_everything_or_nothing_in_mysql(mysql_app, monkeypatch):
    client, concept_id = mysql_student(mysql_app, CountingGrader())
    session_id = start(client)
    teach(client, session_id, concept_id)
    monkeypatch.setattr(teaching, "mastery_at_finish", failing)

    with pytest.raises(RuntimeError):
        finish(client, session_id)
    db.session.rollback()

    assert db.session.get(TeachingSession, session_id).finished_at is None
    assert db.session.scalars(db.select(XPAward)).all() == []
    assert db.session.scalars(db.select(ConceptProgress)).all() == []
    assert db.session.get(User, client.user.id).total_xp == 0


class SlowGrader(CountingGrader):
    """Takes a moment to grade, like Gemini, and counts how often it is asked."""

    def __init__(self):
        super().__init__(correct=2)
        self.calls = 0

    def grade(self, concepts):
        self.calls += 1
        time.sleep(1.5)
        return super().grade(concepts)


@pytest.mark.mysql
def test_pressing_finish_twice_at_once_grades_once(mysql_app):
    grader = SlowGrader()
    client, concept_id = mysql_student(mysql_app, grader)
    session_id = start(client)
    teach(client, session_id, concept_id)
    second = mysql_app.test_client()  # the same student, as a second browser tab
    second.post("/api/auth/login", json={"username": "tester", "password": TEST_PASSWORD})

    replies = {}

    def press(name, browser):
        try:
            # Its own app context, so its own database session and connection, as each request
            # has on a real server (threads can otherwise inherit the test's context)
            with mysql_app.app_context():
                response = browser.post(f"/api/sessions/{session_id}/finish")
                replies[name] = (response.status_code, response.get_json())
        except Exception as error:  # noqa: BLE001 (any failure is what this test looks for)
            replies[name] = (None, repr(error))

    presses = [
        threading.Thread(target=press, args=("first", client)),
        threading.Thread(target=press, args=("second", second)),
    ]
    for thread in presses:
        thread.start()
    for thread in presses:
        thread.join(timeout=30)

    assert replies["first"][0] == replies["second"][0] == 200, replies
    assert replies["first"][1]["progress"] == replies["second"][1]["progress"]
    assert grader.calls == 1
    db.session.expire_all()
    assert len(db.session.scalars(db.select(XPAward)).all()) == 1
