"""Tests for storing teaching sessions, lessons, and seatwork questions (DEC-028, step 4.2)."""

from datetime import datetime

import pytest
from sqlalchemy.exc import IntegrityError

from bybe.extensions import db
from bybe.models import Concept, StudyModule, TeachingAttempt, TeachingSession

QUESTIONS = [
    {
        "question": "What does a stack's push do?",
        "answer_quote": "Push adds an item to the top of the stack.",
        "kind": "key_term",
    },
    {
        "question": "Which item does pop remove?",
        "answer_quote": "Pop removes the item at the top of the stack.",
        "kind": "key_term",
    },
]

NEEDS = {
    "wrong_ideas": [
        {
            "student_quote": "pop removes the bottom item",
            "notes_quote": "Pop removes the item at the top of the stack.",
        }
    ],
    "unsure_ideas": [],
    "missing_points": ["Peek looks at the top item"],
    "unexplained_terms": ["LIFO"],
}

RESULTS = {
    "concepts": [{"concept_id": 1, "score": "1/2", "verdicts": ["correct", "not_taught"]}],
    "lino_summary": "I learned that stacks are like piles of plates! 🦆",
}


def save_concept():
    """Save a module with one concept and return the concept."""
    module = StudyModule(title="Stacks", content="Push adds an item to the top of the stack.")
    concept = Concept(position=1, title="Stacks", content="Push adds an item to the top.")
    module.concepts.append(concept)
    db.session.add(module)
    db.session.commit()
    return concept


def save_lesson(teaching_session, concept, explanation="A stack is like a pile of plates."):
    attempt = TeachingAttempt(
        teaching_session=teaching_session,
        concept=concept,
        lesson_type="feynman",
        explanation=explanation,
        lino_reaction="Oh, like plates! Which plate comes off first?",
        needs=NEEDS,
        simplicity=0.8,
    )
    db.session.add(attempt)
    db.session.commit()
    return attempt


def test_a_new_session_is_not_finished(app):
    teaching_session = TeachingSession()
    db.session.add(teaching_session)
    db.session.commit()
    session_id = teaching_session.id

    db.session.expunge_all()
    loaded = db.session.get(TeachingSession, session_id)

    assert isinstance(loaded.created_at, datetime)
    assert loaded.finished_at is None
    assert loaded.results is None
    assert not loaded.is_finished
    assert loaded.attempts == []


def test_a_lesson_is_saved_with_its_session_and_concept(app):
    concept = save_concept()
    teaching_session = TeachingSession()
    attempt_id = save_lesson(teaching_session, concept).id

    db.session.expunge_all()
    loaded = db.session.get(TeachingAttempt, attempt_id)

    assert loaded.teaching_session.attempts == [loaded]
    assert loaded.concept.title == "Stacks"
    assert loaded.lesson_type == "feynman"
    assert loaded.explanation == "A stack is like a pile of plates."
    assert loaded.lino_reaction == "Oh, like plates! Which plate comes off first?"
    assert loaded.needs == NEEDS
    assert loaded.simplicity == 0.8


def test_lessons_load_in_the_order_they_were_taught(app):
    concept = save_concept()
    teaching_session = TeachingSession()
    for word in ("first", "second", "third"):
        save_lesson(teaching_session, concept, explanation=f"My {word} explanation.")
    session_id = teaching_session.id

    db.session.expunge_all()
    lessons = db.session.get(TeachingSession, session_id).attempts

    assert [lesson.explanation for lesson in lessons] == [
        "My first explanation.",
        "My second explanation.",
        "My third explanation.",
    ]


def test_needs_default_to_an_empty_dict(app):
    concept = save_concept()
    attempt = TeachingAttempt(
        teaching_session=TeachingSession(),
        concept=concept,
        lesson_type="feynman",
        explanation="A stack is a pile.",
        lino_reaction="A pile!",
    )
    db.session.add(attempt)
    db.session.commit()

    assert attempt.needs == {}
    assert attempt.simplicity is None


def test_a_lesson_needs_a_session(app):
    concept = save_concept()
    db.session.add(
        TeachingAttempt(
            concept=concept,
            lesson_type="feynman",
            explanation="A stack is a pile.",
            lino_reaction="A pile!",
        )
    )

    with pytest.raises(IntegrityError):
        db.session.commit()


def test_a_graded_session_keeps_its_results(app):
    teaching_session = TeachingSession(finished_at=datetime(2026, 11, 25, 8, 30), results=RESULTS)
    db.session.add(teaching_session)
    db.session.commit()
    session_id = teaching_session.id

    db.session.expunge_all()
    loaded = db.session.get(TeachingSession, session_id)

    assert loaded.is_finished
    assert loaded.results == RESULTS


def test_session_to_dict_lists_its_lessons_and_results(app):
    concept = save_concept()
    teaching_session = TeachingSession(finished_at=datetime(2026, 11, 25, 8, 30), results=RESULTS)
    attempt = save_lesson(teaching_session, concept)

    data = teaching_session.to_dict()

    assert data["id"] == teaching_session.id
    assert data["created_at"].endswith("Z")
    assert data["finished_at"] == "2026-11-25T08:30:00Z"
    assert data["results"] == RESULTS
    assert data["lessons"] == [attempt.to_dict()]
    assert data["lessons"][0]["concept_id"] == concept.id
    assert data["lessons"][0]["concept_title"] == "Stacks"
    assert data["lessons"][0]["needs"] == NEEDS


def test_an_unfinished_session_has_no_finish_time_in_to_dict(app):
    teaching_session = TeachingSession()
    db.session.add(teaching_session)
    db.session.commit()

    assert teaching_session.to_dict()["finished_at"] is None


def test_deleting_a_session_deletes_its_lessons(app):
    concept = save_concept()
    teaching_session = TeachingSession()
    save_lesson(teaching_session, concept)

    db.session.delete(teaching_session)
    db.session.commit()

    assert db.session.scalars(db.select(TeachingAttempt)).all() == []
    assert db.session.get(Concept, concept.id) is not None  # the concept stays


def test_seatwork_questions_are_empty_until_written(app):
    concept = save_concept()

    assert concept.seatwork_questions is None


def test_seatwork_questions_are_stored_but_not_shown_in_to_dict(app):
    concept = save_concept()
    concept.seatwork_questions = QUESTIONS
    db.session.commit()
    concept_id = concept.id

    db.session.expunge_all()
    loaded = db.session.get(Concept, concept_id)

    assert loaded.seatwork_questions == QUESTIONS
    assert "seatwork_questions" not in loaded.to_dict()  # the questions carry their answers


@pytest.mark.mysql
def test_teaching_storage_works_in_mysql(mysql_app):
    concept = save_concept()
    concept.seatwork_questions = QUESTIONS
    teaching_session = TeachingSession(finished_at=datetime(2026, 11, 25, 8, 30), results=RESULTS)
    long_explanation = "word " * 600
    save_lesson(teaching_session, concept, explanation=long_explanation)
    session_id, concept_id = teaching_session.id, concept.id

    db.session.expunge_all()
    loaded = db.session.get(TeachingSession, session_id)

    assert loaded.results == RESULTS  # including the emoji
    assert loaded.attempts[0].explanation == long_explanation
    assert loaded.attempts[0].needs == NEEDS
    assert db.session.get(Concept, concept_id).seatwork_questions == QUESTIONS


@pytest.mark.mysql
def test_deleting_a_module_deletes_lessons_about_its_concepts_in_mysql(mysql_app):
    concept = save_concept()
    teaching_session = TeachingSession()
    save_lesson(teaching_session, concept)
    module_id, session_id = concept.study_module_id, teaching_session.id

    db.session.expunge_all()
    db.session.delete(db.session.get(StudyModule, module_id))
    db.session.commit()

    assert db.session.scalars(db.select(TeachingAttempt)).all() == []
    assert db.session.get(TeachingSession, session_id) is not None  # the session stays
