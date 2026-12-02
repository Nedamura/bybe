"""Tests for Lino's memory per concept: the review ladder (DEC-029, step 5.3a)."""

from datetime import date, timedelta

import pytest
import test_progress_awards as awards
from test_progress_awards import DAY_1, DAY_1_LATER, DAY_2, me, session
from test_sessions import WRONG_POP, finish, heard, start, teach

from bybe.ai.exceptions import AIServiceUnavailable
from bybe.config import Config
from bybe.extensions import db
from bybe.models import ConceptProgress, TeachingSession
from bybe.progress.memory import remember_session
from bybe.progress.rules import next_ladder_step

# The same fixtures as the award tests: a fake grader, a settable clock, and four concepts
grader, clock, concept_ids = awards.grader, awards.clock, awards.concept_ids

CONFIG = {"REVIEW_LADDER_DAYS": Config.REVIEW_LADDER_DAYS, "REVIEW_PASS_SHARE": 0.5}
TODAY = date(2026, 11, 28)


def ladder(step, correct, out_of, wrong_idea=False, due_on=TODAY):
    """(step, days until the next review) after grading a concept that was due today."""
    if step is None:
        due_on = None
    new_step, next_review_on = next_ladder_step(
        step, due_on, correct, out_of, wrong_idea, TODAY, CONFIG
    )
    return new_step, (next_review_on - TODAY).days


# ---------------------------------------------------------------- the ladder rule


@pytest.mark.parametrize("correct", [0, 1, 3])
def test_a_concept_graded_for_the_first_time_starts_on_the_first_step(correct):
    assert ladder(None, correct, 3) == (0, 1)


def test_at_least_half_right_moves_one_step_up():
    assert ladder(0, 2, 3) == (1, 3)
    assert ladder(1, 1, 2) == (2, 7)  # exactly half counts
    assert ladder(3, 3, 3) == (4, 30)


def test_the_top_step_stays_at_the_top():
    assert ladder(4, 3, 3) == (4, 30)


def test_less_than_half_right_moves_one_step_down():
    assert ladder(3, 1, 3) == (2, 7)
    assert ladder(0, 0, 3) == (0, 1)  # never below the first step


def test_a_confirmed_wrong_idea_goes_back_to_the_first_step():
    assert ladder(3, 3, 3, wrong_idea=True) == (0, 1)


def test_every_answer_unsure_keeps_the_step_and_asks_again_tomorrow():
    assert ladder(2, 0, 0) == (2, 1)
    assert ladder(None, 0, 0) == (0, 1)


def test_an_overdue_concept_moves_like_a_due_one():
    assert ladder(1, 3, 3, due_on=TODAY - timedelta(days=5)) == (2, 7)


def test_extra_practice_before_it_is_due_keeps_the_step_and_restarts_the_timer():
    early = TODAY + timedelta(days=4)
    assert ladder(2, 3, 3, due_on=early) == (2, 7)
    assert ladder(2, 0, 3, due_on=early) == (2, 7)


def test_a_wrong_idea_in_extra_practice_still_goes_back_to_the_first_step():
    assert ladder(2, 3, 3, wrong_idea=True, due_on=TODAY + timedelta(days=4)) == (0, 1)


# ---------------------------------------------------------------- remembered at finish


def memory_of(client, concept_id):
    return db.session.scalar(
        db.select(ConceptProgress).where(
            ConceptProgress.user_id == client.user.id, ConceptProgress.concept_id == concept_id
        )
    )


def test_finishing_a_session_remembers_each_concept(client, grader, clock, concept_ids):
    session(client, concept_ids, lessons=2)

    # The grader marks the session's first 2 questions correct: both on the first concept. The
    # second concept answered nothing, so only one stretch question counts for it (DEC-039)
    for concept_id, correct, out_of in zip(concept_ids[:2], [2, 0], [3, 1], strict=True):
        assert memory_of(client, concept_id).to_dict() == {
            "concept_id": concept_id,
            "step": 0,
            "next_review_on": "2026-11-29",
            "last_graded_on": "2026-11-28",
            "times_graded": 1,
            "last_score": {"correct": correct, "out_of": out_of},
            "open_needs": {
                "wrong_ideas": [],
                "unsure_ideas": [],
                "missing_points": ["Peek looks at the top item"],
                "unexplained_terms": [],
            },
            "set_aside_on": None,  # taught in the Active Pool, so it is active
        }
    assert memory_of(client, concept_ids[2]) is None  # not taught, so nothing to remember


def test_a_good_review_the_next_day_moves_up_the_ladder(client, grader, clock, concept_ids):
    session(client, concept_ids)
    clock.now = DAY_2

    session(client, concept_ids)

    memory = memory_of(client, concept_ids[0])
    assert (memory.step, str(memory.next_review_on), memory.times_graded) == (1, "2026-12-02", 2)


def test_teaching_again_the_same_day_does_not_move_up(client, grader, clock, concept_ids):
    session(client, concept_ids)
    clock.now = DAY_1_LATER  # not due until tomorrow: extra practice

    session(client, concept_ids)

    memory = memory_of(client, concept_ids[0])
    assert (memory.step, str(memory.next_review_on)) == (0, "2026-11-29")


def test_a_wrong_idea_lino_believed_is_remembered(app, client, grader, clock, concept_ids):
    session(client, concept_ids)
    clock.now = DAY_2
    session(client, concept_ids)  # up to the 3-day step
    app.extensions["lesson_services"].listener.answer = heard()  # Lino believes WRONG_POP
    clock.now = DAY_2 + timedelta(days=3)

    session(client, concept_ids)

    memory = memory_of(client, concept_ids[0])
    assert memory.step == 0
    assert memory.has_wrong_idea
    assert memory.open_needs["wrong_ideas"] == [WRONG_POP.model_dump(exclude={"kind"})]


def test_a_failed_grading_remembers_nothing(client, grader, clock, concept_ids):
    grader.error = AIServiceUnavailable("Every model was busy.")
    session_id = start(client)
    teach(client, session_id, concept_ids[0])

    assert finish(client, session_id).status_code == 503

    assert db.session.scalars(db.select(ConceptProgress)).all() == []


def test_improvement_xp_uses_the_remembered_score(client, grader, clock, concept_ids):
    grader.correct = 1
    session(client, concept_ids)
    assert memory_of(client, concept_ids[0]).last_correct == 1
    grader.correct = 3

    progress = session(client, concept_ids)["progress"]

    assert progress["xp"]["improvement"] == 10
    assert memory_of(client, concept_ids[0]).last_correct == 3


def test_a_session_without_an_owner_remembers_nothing(app):
    ownerless = TeachingSession()
    db.session.add(ownerless)
    db.session.commit()

    assert remember_session(ownerless, {"concepts": []}, app.config, DAY_1) == []


def test_the_memory_belongs_to_the_student_who_taught(client, grader, clock, concept_ids):
    session(client, concept_ids)

    memories = db.session.scalars(db.select(ConceptProgress)).all()
    assert [(memory.user_id, memory.concept_id) for memory in memories] == [
        (me(client).id, concept_ids[0])
    ]
