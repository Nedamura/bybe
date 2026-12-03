"""Tests for the teaching session endpoints: /api/sessions (DEC-028, step 4.6).

Gemini is replaced by fakes, so these tests check the wiring, the saving, and the replies.
"""

import pytest
from conftest import put_in_pool, sign_up_and_in

from bybe.ai.exceptions import AIServiceUnavailable
from bybe.ai.gemini_listener import Correction, ListenAnswer, WrongIdea
from bybe.ai.gemini_seatwork import GradeAnswer, Question, QuestionsAnswer, Verdict
from bybe.extensions import db
from bybe.lessons.teaching import LessonServices
from bybe.models import Concept, ConceptProgress, StudyModule, TeachingAttempt, TeachingSession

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
    kind="false",
)


def heard(**changes):
    fields = {
        "in_english": True,
        "on_topic": True,
        "wrong_ideas": [WRONG_POP],
        "corrected_wrong_ideas": [],
        "missing_points": ["Peek looks at the top item"],
        "unexplained_terms": [],
        "simplicity": 0.8,
        "topics": [],
        "lino_reaction": "Plates! But how do you get the bottom plate out?",
        "lino_got_it_reaction": "Ohhh, the top plate comes off first. I get it now!",
    }
    fields.update(changes)
    return ListenAnswer(**fields)


class FakeListener:
    def __init__(self, answer=None, error=None):
        self.answer, self.error, self.calls = answer or heard(), error, 0
        self.heard = []  # what Lino was given each time: (explanation, earlier turns, last)
        self.topics = []  # the topics Lino was given each time
        self.earlier_wrong = []  # the earlier wrong ideas Lino was given each time (DEC-037)

    def listen(
        self,
        concept_title,
        concept_text,
        explanation,
        earlier_turns=(),
        last=False,
        topics=(),
        earlier_wrong_ideas=(),
    ):
        self.calls += 1
        self.heard.append((explanation, list(earlier_turns), last))
        self.topics.append(list(topics))
        self.earlier_wrong.append(list(earlier_wrong_ideas))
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
    assert lesson["needs"]["wrong_ideas"] == [WRONG_POP.model_dump(exclude={"kind"})]
    assert lesson["simplicity"] == 0.8
    assert lesson.pop("messages_left") == 3  # replies still allowed about this concept
    assert lesson.pop("detour") is None  # Lino believes a wrong idea: no detour (DEC-043)
    session = client.get(f"{SESSIONS_URL}/{session_id}").get_json()
    assert session["lessons"] == [lesson]
    assert session["detours"] == {str(concept_id): None}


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
    response = teach(client, start(client), concept_id, "Stacks are plates.")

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
    assert results["score"] == {"correct": 0, "out_of": 1}  # nothing answered: one stretch question
    assert results["lino_summary"] == "I learned about plates!"
    concept_results = results["concepts"][0]
    assert concept_results["lino_believes"] == [WRONG_POP.model_dump(exclude={"kind"})]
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
    # Every stored question is graded (DEC-039), starting further along each time
    assert [q for _, q, _ in first[0].questions] == [f"Question {n}?" for n in (1, 2, 3, 4, 5)]
    assert [q for _, q, _ in second[0].questions] == [f"Question {n}?" for n in (4, 5, 1, 2, 3)]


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
    assert response.get_json()["results"]["score"] == {"correct": 0, "out_of": 1}  # one stretch


# ---------------------------------------------------------------- Teach Lino replies (step 7.6)

REPLY = "From the top, not the bottom."


def test_a_reply_lets_lino_hear_the_earlier_turns(client, services, concept_id):
    session_id = start(client)
    first = teach(client, session_id, concept_id).get_json()

    response = teach(client, session_id, concept_id, REPLY)

    assert response.status_code == 201
    assert response.get_json()["messages_left"] == 2
    first_heard, reply_heard = services.listener.heard
    assert first_heard == (EXPLANATION, [], False)  # the first explanation is heard on its own
    assert reply_heard == (REPLY, [(EXPLANATION, first["lino_reaction"])], False)


def test_replies_have_a_lower_minimum_than_the_first_explanation(client, services, concept_id):
    session_id = start(client)

    too_short_to_start = teach(client, session_id, concept_id, "Plates on a pile.")
    teach(client, session_id, concept_id)
    short_reply = teach(client, session_id, concept_id, "Top, not bottom.")
    too_short_reply = teach(client, session_id, concept_id, "The top.")

    assert too_short_to_start.status_code == 400
    assert too_short_to_start.get_json()["error_code"] == "TOO_SHORT"
    assert short_reply.status_code == 201
    assert too_short_reply.status_code == 400
    assert too_short_reply.get_json()["error"] == "Please write at least 3 words (you wrote 2)."


def test_a_short_reply_in_the_notes_own_words_is_not_called_copied(client, services, concept_id):
    session_id = start(client)
    teach(client, session_id, concept_id)

    # Every 3-word phrase of this reply is in the notes, but it is far too short to judge
    response = teach(client, session_id, concept_id, "Pop removes the item at the top")

    assert response.status_code == 201


def test_a_long_copied_reply_is_still_rejected(client, services, concept_id):
    session_id = start(client)
    teach(client, session_id, concept_id)

    response = teach(
        client,
        session_id,
        concept_id,
        "A stack is a collection where the last item added is the first one removed. "
        "Push adds an item to the top of the stack.",
    )

    assert response.status_code == 400
    assert response.get_json()["error_code"] == "COPIED"


def test_a_definition_that_names_the_concept_is_not_called_copied(client, services, concept_id):
    """DEC-028 amendment (2026-12-03): "a stack is" is the concept's name, not copying. Counting
    it, 4 of these 10 phrases are in the notes (0.40, rejected); without it, 2 of 8 (0.25)."""
    session_id = start(client)
    teach(client, session_id, concept_id)

    response = teach(
        client, session_id, concept_id, "A stack is a collection where you only ever touch the newest item"
    )

    assert response.status_code == 201


def test_the_fourth_message_is_the_last_about_a_concept(client, services, concept_id):
    session_id = start(client)
    teach(client, session_id, concept_id)
    for _ in range(2):
        teach(client, session_id, concept_id, REPLY)

    fourth = teach(client, session_id, concept_id, REPLY)
    fifth = teach(client, session_id, concept_id, REPLY)

    assert fourth.status_code == 201
    assert fourth.get_json()["messages_left"] == 0
    assert services.listener.heard[-1][2] is True  # Lino is told it is the last message
    assert len(services.listener.heard[-1][1]) == 3  # and hears the three turns before it
    assert fifth.status_code == 409
    assert fifth.get_json()["error_code"] == "CONVERSATION_FULL"
    assert services.listener.calls == 4  # the fifth cost no request
    assert len(saved_lessons()) == 4


def test_the_message_limit_is_per_concept(client, services, concept_id):
    other = Concept(
        study_module_id=db.session.get(Concept, concept_id).study_module_id,
        position=2,
        title="Queues",
        content=NOTES,
    )
    db.session.add(other)
    db.session.commit()
    session_id = start(client)
    for _ in range(4):  # LESSON_MAX_MESSAGES about one concept
        teach(client, session_id, concept_id)

    response = teach(client, session_id, other.id)

    assert response.status_code == 201
    assert response.get_json()["messages_left"] == 3
    assert services.listener.heard[-1][1] == []  # a new concept starts a new conversation


def test_a_conversation_earns_teaching_xp_once(client, services, concept_id):
    session_id = start(client)
    teach(client, session_id, concept_id)
    teach(client, session_id, concept_id, REPLY)
    teach(client, session_id, concept_id, REPLY)

    progress = finish(client, session_id).get_json()["progress"]

    assert progress["xp"]["teaching"] == 10  # one concept taught: one lesson (DEC-031 item 4)


def test_lino_is_given_the_concepts_topics_and_the_guide_carries_over(
    client, services, concept_id
):
    from bybe.ai.gemini_listener import TopicState

    session_id = start(client)
    services.listener.answer = heard(
        wrong_ideas=[], topics=[TopicState(topic="stack", state="explained")]
    )
    first = teach(client, session_id, concept_id).get_json()
    services.listener.answer = heard(topics=[TopicState(topic="stack", state="mentioned")])
    reply = teach(client, session_id, concept_id, REPLY).get_json()

    assert services.listener.topics[0] == ["stack"]  # the concept's key terms
    assert first["needs"]["topics"] == {"stack": "explained"}
    assert reply["needs"]["topics"] == {"stack": "explained"}  # never goes back


def test_a_five_word_first_explanation_is_enough(client, services, concept_id):
    response = teach(client, start(client), concept_id, "Stacks keep the newest plate.")

    assert response.status_code == 201


def test_lino_says_he_gets_it_and_the_flag_is_saved(client, services, concept_id):
    from bybe.ai.gemini_listener import TopicState

    session_id = start(client)
    services.listener.answer = heard(
        wrong_ideas=[], topics=[TopicState(topic="stack", state="explained")]
    )

    lesson = teach(client, session_id, concept_id).get_json()

    assert lesson["lino_reaction"] == "Ohhh, the top plate comes off first. I get it now!"
    assert lesson["needs"]["lino_gets_it"] is True
    assert lesson["messages_left"] == 3  # the student can still add more
    saved = client.get(f"{SESSIONS_URL}/{session_id}").get_json()["lessons"][0]
    assert saved["needs"]["lino_gets_it"] is True  # so a reload shows it too


# ---------------------------------------------------------------- corrections (DEC-037)


def test_a_corrected_mistake_is_not_believed_at_seatwork(client, services, concept_id):
    session_id = start(client)
    teach(client, session_id, concept_id)  # Lino picks up WRONG_POP
    services.listener.answer = heard(
        wrong_ideas=[],
        corrected_wrong_ideas=[
            Correction(earlier_quote=WRONG_POP.student_quote, correction_quote=REPLY)
        ],
    )

    reply = teach(client, session_id, concept_id, REPLY).get_json()
    results = finish(client, session_id).get_json()["results"]

    assert services.listener.earlier_wrong == [[], [WRONG_POP.student_quote]]
    assert reply["needs"]["corrected_ideas"] == [WRONG_POP.student_quote]
    assert results["concepts"][0]["lino_believes"] == []
    memory = ConceptProgress.query.one()
    assert memory.open_needs["wrong_ideas"] == []
    assert not memory.has_wrong_idea  # so the concept is not tagged "Needs fixing"


def test_an_uncorrected_mistake_is_still_believed(client, services, concept_id):
    session_id = start(client)
    teach(client, session_id, concept_id)
    services.listener.answer = heard(
        wrong_ideas=[],
        corrected_wrong_ideas=[Correction(earlier_quote="something else", correction_quote=REPLY)],
    )

    teach(client, session_id, concept_id, REPLY)
    results = finish(client, session_id).get_json()["results"]

    assert results["concepts"][0]["lino_believes"] == [WRONG_POP.model_dump(exclude={"kind"})]


def test_lino_checks_the_notes_once_on_the_reply_after_a_mistake(client, services, concept_id):
    session_id = start(client)
    teach(client, session_id, concept_id)  # message 1: Lino picks up WRONG_POP
    services.listener.answer = heard(wrong_ideas=[])  # replies that don't correct it

    second = teach(client, session_id, concept_id, REPLY).get_json()
    third = teach(client, session_id, concept_id, REPLY).get_json()

    assert second["lino_reaction"].startswith("Hmm, wait. Before we go on, your notes say")
    assert WRONG_POP.notes_quote in second["lino_reaction"]
    assert second["needs"]["notes_checked"] == [WRONG_POP.student_quote]
    assert third["lino_reaction"] == "Plates! But how do you get the bottom plate out?"  # once only
