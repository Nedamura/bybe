"""Tests for the teaching session endpoints: /api/sessions (DEC-028, step 4.6).

Gemini is replaced by fakes, so these tests check the wiring, the saving, and the replies.
"""

import pytest
from conftest import put_in_pool, sign_up_and_in

from bybe.ai.exceptions import AIServiceUnavailable
from bybe.ai.gemini_listener import ListenAnswer, WrongIdea
from bybe.ai.gemini_seatwork import GradeAnswer, Question, QuestionsAnswer, Verdict
from bybe.extensions import db
from bybe.lessons.teaching import LessonServices
from bybe.models import Concept, StudyModule, TeachingAttempt, TeachingSession

SESSIONS_URL = "/api/sessions"

NOTES = (
    "Stacks\n"
    "A stack is a collection where the last item added is the first one removed.\n"
    "Push adds an item to the top of the stack.\n"
    "Pop removes the item at the top of the stack.\n"
    "Peek looks at the top item without removing it.\n"
    "Stacks are used for undo features."
)

QUESTIONS = [
    Question(question=f"Question {n}?", answer_quote=quote, kind="key_term")
    for n, quote in enumerate(
        [
            "the last item added is the first one removed",
            "Push adds an item to the top of the stack.",
            "Pop removes the item at the top of the stack.",
            "Peek looks at the top item without removing it.",
            "Stacks are used for undo features.",
        ],
        start=1,
    )
]

EXPLANATION = (
    "A stack is like a pile of plates in the cafeteria. You push a new plate onto the top of "
    "the pile, and when you pop, you take the plate from the bottom of the pile first."
)

WRONG_POP = WrongIdea(
    student_quote="when you pop, you take the plate from the bottom of the pile first",
    notes_quote="Pop removes the item at the top of the stack.",
)


def heard(**changes):
    fields = {
        "in_english": True,
        "on_topic": True,
        "wrong_ideas": [WRONG_POP],
        "missing_points": ["Peek looks at the top item"],
        "unexplained_terms": [],
        "simplicity": 0.8,
        "lino_reaction": "Plates! But how do you get the bottom plate out?",
    }
    fields.update(changes)
    return ListenAnswer(**fields)


class FakeListener:
    def __init__(self, answer=None, error=None):
        self.answer, self.error, self.calls = answer or heard(), error, 0

    def listen(self, concept_title, concept_text, explanation):
        self.calls += 1
        if self.error:
            raise self.error
        return self.answer


class FakeQuestionWriter:
    def __init__(self):
        self.calls = 0

    def write(self, concept_title, concept_text):
        self.calls += 1
        return QuestionsAnswer(questions=QUESTIONS)


class FakeGrader:
    """Answers every question it is sent as "not taught", unless told to fail."""

    def __init__(self, error=None):
        self.error, self.requests = error, []

    def grade(self, concepts):
        self.requests.append(concepts)
        if self.error:
            raise self.error
        ids = [question_id for concept in concepts for question_id, _, _ in concept.questions]
        verdicts = [
            Verdict(question_id=i, verdict="not_taught", student_quote="", lino_answer="")
            for i in ids
        ]
        return GradeAnswer(verdicts=verdicts, lino_summary="I learned about plates!")


@pytest.fixture
def services(app):
    """Fake Gemini helpers, swapped into the app for each test."""
    fakes = LessonServices(FakeListener(), FakeQuestionWriter(), FakeGrader())
    app.extensions["lesson_services"] = fakes
    return fakes


@pytest.fixture
def concept_id(client):
    module = StudyModule(user_id=client.user.id, title="Data structures", content=NOTES)
    module.concepts.append(Concept(position=1, title="Stacks", content=NOTES, key_terms=["stack"]))
    db.session.add(module)
    db.session.commit()
    put_in_pool(module)
    return module.concepts[0].id


def start(client):
    return client.post(SESSIONS_URL).get_json()["id"]


def teach(client, session_id, concept_id, explanation=EXPLANATION, **extra):
    body = {"concept_id": concept_id, "explanation": explanation, **extra}
    return client.post(f"{SESSIONS_URL}/{session_id}/lessons", json=body)


def finish(client, session_id):
    return client.post(f"{SESSIONS_URL}/{session_id}/finish")


def saved_lessons():
    return db.session.scalars(db.select(TeachingAttempt)).all()


# ---------------------------------------------------------------- starting and reading sessions


def test_starts_an_empty_session(client):
    response = client.post(SESSIONS_URL)

    assert response.status_code == 201
    data = response.get_json()
    assert data["lessons"] == []
    assert data["finished_at"] is None
    assert data["results"] is None
    assert client.get(f"{SESSIONS_URL}/{data['id']}").get_json() == data


@pytest.mark.parametrize(
    "method, path",
    [("get", ""), ("post", "/lessons"), ("post", "/finish")],
    ids=["get", "lessons", "finish"],
)
def test_unknown_session_is_not_found(client, services, method, path):
    response = getattr(client, method)(f"{SESSIONS_URL}/999{path}", json={})

    assert response.status_code == 404
    assert response.get_json()["error_code"] == "SESSION_NOT_FOUND"


# ---------------------------------------------------------------- teaching a lesson


def test_teaching_a_lesson_saves_what_lino_heard(client, services, concept_id):
    session_id = start(client)

    response = teach(client, session_id, concept_id, f"  {EXPLANATION}  ")

    assert response.status_code == 201
    lesson = response.get_json()
    assert lesson["lino_reaction"] == "Plates! But how do you get the bottom plate out?"
    assert lesson["lesson_type"] == "feynman"
    assert lesson["concept_title"] == "Stacks"  # shown at the top while teaching
    assert lesson["explanation"] == EXPLANATION  # sanitised
    assert lesson["needs"]["wrong_ideas"] == [WRONG_POP.model_dump()]
    assert lesson["simplicity"] == 0.8
    session = client.get(f"{SESSIONS_URL}/{session_id}").get_json()
    assert session["lessons"] == [lesson]


@pytest.mark.parametrize(
    "body, error_code",
    [
        ({"explanation": EXPLANATION}, "NO_CONCEPT"),
        ({"concept_id": "1", "explanation": EXPLANATION}, "NO_CONCEPT"),
        ({"concept_id": True, "explanation": EXPLANATION}, "NO_CONCEPT"),
        ({"concept_id": 1, "explanation": "   "}, "NO_EXPLANATION"),
        (
            {"concept_id": 1, "explanation": EXPLANATION, "lesson_type": "socratic"},
            "UNKNOWN_LESSON_TYPE",
        ),
    ],
    ids=["no-concept", "concept-as-text", "concept-as-true", "empty-explanation", "socratic"],
)
def test_rejects_a_lesson_request_in_the_wrong_shape(
    client, services, concept_id, body, error_code
):
    response = client.post(f"{SESSIONS_URL}/{start(client)}/lessons", json=body)

    assert response.status_code == 400
    assert response.get_json()["error_code"] == error_code
    assert services.listener.calls == 0


def test_unknown_concept_is_not_found(client, services):
    response = teach(client, start(client), 999)

    assert response.status_code == 404
    assert response.get_json()["error_code"] == "CONCEPT_NOT_FOUND"


def test_a_free_check_rejection_costs_no_request_and_saves_nothing(client, services, concept_id):
    response = teach(client, start(client), concept_id, "Too short to teach Lino anything.")

    assert response.status_code == 400
    assert response.get_json()["error_code"] == "TOO_SHORT"
    assert services.listener.calls == 0
    assert saved_lessons() == []


def test_an_off_topic_explanation_is_rejected_and_not_saved(client, services, concept_id):
    services.listener.answer = heard(on_topic=False)

    response = teach(client, start(client), concept_id)

    assert response.status_code == 400
    assert response.get_json()["error_code"] == "OFF_TOPIC"
    assert saved_lessons() == []


def test_lino_taking_a_nap_saves_nothing(client, services, concept_id):
    services.listener.error = AIServiceUnavailable("Every model was busy.")

    response = teach(client, start(client), concept_id)

    assert response.status_code == 503
    assert response.get_json() == {
        "error_code": "LINO_UNAVAILABLE",
        "error": "Lino is taking a nap. Please try again in a few minutes.",
    }
    assert saved_lessons() == []


# ---------------------------------------------------------------- finishing


def test_finishing_without_lessons_is_rejected(client, services):
    response = finish(client, start(client))

    assert response.status_code == 400
    assert response.get_json()["error_code"] == "NO_LESSONS"


def test_finishing_grades_lino_and_saves_the_results(client, services, concept_id):
    session_id = start(client)
    teach(client, session_id, concept_id)

    response = finish(client, session_id)

    assert response.status_code == 200
    data = response.get_json()
    assert data["finished_at"] is not None
    results = data["results"]
    assert results["score"] == {"correct": 0, "out_of": 3}
    assert results["lino_summary"] == "I learned about plates!"
    concept_results = results["concepts"][0]
    assert concept_results["lino_believes"] == [WRONG_POP.model_dump()]
    assert concept_results["seatwork"][0]["question"] == "Question 3?"  # about the wrong idea
    assert db.session.get(Concept, concept_id).seatwork_questions is not None  # stored
    assert client.get(f"{SESSIONS_URL}/{session_id}").get_json() == data


def test_finishing_again_returns_the_saved_results_without_a_request(client, services, concept_id):
    session_id = start(client)
    teach(client, session_id, concept_id)
    first = finish(client, session_id).get_json()

    second = finish(client, session_id)

    assert second.status_code == 200
    assert second.get_json() == first
    assert len(services.grader.requests) == 1


def test_no_lessons_can_be_added_after_finishing(client, services, concept_id):
    session_id = start(client)
    teach(client, session_id, concept_id)
    finish(client, session_id)

    response = teach(client, session_id, concept_id)

    assert response.status_code == 409
    assert response.get_json()["error_code"] == "SESSION_FINISHED"


def test_when_grading_fails_the_session_stays_open_and_questions_are_kept(
    client, services, concept_id
):
    session_id = start(client)
    teach(client, session_id, concept_id)
    services.grader.error = AIServiceUnavailable("Every model was busy.")

    response = finish(client, session_id)

    assert response.status_code == 503
    assert response.get_json()["error_code"] == "LINO_UNAVAILABLE"
    db.session.expire_all()  # reload from the database (keeps the signed-in student attached)
    assert db.session.get(TeachingSession, session_id).finished_at is None
    assert db.session.get(Concept, concept_id).seatwork_questions is not None

    services.grader.error = None  # Lino wakes up: finishing works, without writing questions again
    assert finish(client, session_id).status_code == 200
    assert services.question_writer.calls == 1


def test_questions_rotate_from_one_session_to_the_next(client, services, concept_id):
    services.listener.answer = heard(wrong_ideas=[])  # no wrong ideas, so plain rotation
    for _ in range(2):
        session_id = start(client)
        teach(client, session_id, concept_id)
        finish(client, session_id)

    first, second = services.grader.requests
    assert [q for _, q, _ in first[0].questions] == ["Question 1?", "Question 2?", "Question 3?"]
    assert [q for _, q, _ in second[0].questions] == ["Question 4?", "Question 5?", "Question 1?"]


# ---------------------------------------------------------------- MySQL


@pytest.mark.mysql
def test_a_whole_session_works_in_mysql(mysql_app):
    fakes = LessonServices(FakeListener(), FakeQuestionWriter(), FakeGrader())
    mysql_app.extensions["lesson_services"] = fakes
    client = sign_up_and_in(mysql_app, "tester")
    module = StudyModule(user_id=client.user.id, title="Data structures", content=NOTES)
    module.concepts.append(Concept(position=1, title="Stacks", content=NOTES))
    db.session.add(module)
    db.session.commit()
    put_in_pool(module)

    session_id = start(client)
    assert teach(client, session_id, module.concepts[0].id).status_code == 201
    response = finish(client, session_id)

    assert response.status_code == 200
    assert response.get_json()["results"]["score"] == {"correct": 0, "out_of": 3}
