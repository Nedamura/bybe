"""Tests for the Knowledge Check before seatwork (DEC-031 item 3, DEC-042, step 6.2).

Gemini is replaced by fakes (the helpers from test_sessions.py, plus a fake checker).
"""

import pytest
from test_sessions import (
    EXPLANATION,
    NOTES,
    FakeGrader,
    FakeListener,
    FakeQuestionWriter,
    finish,
    heard,
    saved_lessons,
    start,
    teach,
)

from bybe.ai.exceptions import AIServiceUnavailable
from bybe.ai.gemini_check import CheckAnswer, GeminiChecker, check_content
from bybe.extensions import db
from bybe.lessons.knowledge_check import NOT_TAUGHT_ANSWER
from bybe.lessons.teaching import LessonServices
from bybe.models import Concept, StudyModule, TeachingSession
from conftest import put_in_pool

SESSIONS_URL = "/api/sessions"
QUESTION = "What happens to the top plate when you pop?"
QUOTE = "when you pop, you take the plate from the bottom of the pile first"


def answered(**changes):
    fields = {
        "in_english": True,
        "on_topic": True,
        "quotes": [QUOTE],
        "lino_answer": "You taught me that when you pop, you take the bottom plate first!",
    }
    fields.update(changes)
    return CheckAnswer(**fields)


class FakeChecker:
    def __init__(self):
        self.reply, self.error, self.asked = answered(), None, []

    def answer(self, concept_title, question, taught):
        self.asked.append((concept_title, question, list(taught)))
        if self.error:
            raise self.error
        return self.reply


@pytest.fixture
def services(app):
    fakes = LessonServices(FakeListener(), FakeQuestionWriter(), FakeGrader(), checker=FakeChecker())
    app.extensions["lesson_services"] = fakes
    return fakes


@pytest.fixture
def concept_id(client):
    module = StudyModule(user_id=client.user.id, title="Data structures", content=NOTES)
    module.concepts.append(Concept(position=1, title="Stacks", content=NOTES, key_terms=["stack"]))
    module.concepts.append(Concept(position=2, title="Queues", content=NOTES, key_terms=["queue"]))
    db.session.add(module)
    db.session.commit()
    put_in_pool(module)
    return module.concepts[0].id


def ask(client, session_id, concept_id, question=QUESTION):
    body = {"concept_id": concept_id, "question": question}
    return client.post(f"{SESSIONS_URL}/{session_id}/knowledge-check", json=body)


def reply(client, session_id, explanation="No, pop takes the plate from the top of the pile."):
    body = {"explanation": explanation}
    return client.post(f"{SESSIONS_URL}/{session_id}/knowledge-check/reply", json=body)


def checked_session(session_id):
    return db.session.get(TeachingSession, session_id)


# ---------------------------------------------------------------- asking Lino


def test_lino_answers_from_what_he_was_taught(client, services, concept_id):
    session_id = start(client)
    teach(client, session_id, concept_id)

    response = ask(client, session_id, concept_id, f"  {QUESTION}  ")

    assert response.status_code == 201
    check = response.get_json()
    assert check == {
        "concept_id": concept_id,
        "concept_title": "Stacks",
        "question": QUESTION,
        "lino_answer": "You taught me that when you pop, you take the bottom plate first!",
        "quotes": [QUOTE],
        "taught": True,
        "reply_id": None,
    }
    # Gemini gets the question and the session's teaching, never the notes
    assert services.checker.asked == [("Stacks", QUESTION, [("Stacks", EXPLANATION)])]
    session = client.get(f"{SESSIONS_URL}/{session_id}").get_json()
    assert session["knowledge_check"] == check


def test_the_question_is_not_saved_as_teaching(client, services, concept_id):
    session_id = start(client)
    teach(client, session_id, concept_id)

    ask(client, session_id, concept_id)

    assert [lesson.explanation for lesson in saved_lessons()] == [EXPLANATION]


def test_without_a_quote_from_the_teaching_lino_says_he_wasnt_taught(client, services, concept_id):
    services.checker.reply = answered(
        quotes=["a stack can also be sorted"],  # not something the student said
        lino_answer="A stack is sorted by size.",
    )
    session_id = start(client)
    teach(client, session_id, concept_id)

    check = ask(client, session_id, concept_id).get_json()

    assert check["lino_answer"] == NOT_TAUGHT_ANSWER
    assert check["quotes"] == []
    assert check["taught"] is False


def test_only_one_question_per_session(client, services, concept_id):
    session_id = start(client)
    teach(client, session_id, concept_id)
    ask(client, session_id, concept_id)

    response = ask(client, session_id, concept_id, "Another question about the stack?")

    assert response.status_code == 409
    assert response.get_json()["error_code"] == "CHECK_USED"
    assert len(services.checker.asked) == 1


def test_the_question_must_be_about_a_concept_taught_in_the_session(client, services, concept_id):
    session_id = start(client)
    teach(client, session_id, concept_id)
    queues = concept_id + 1

    response = ask(client, session_id, queues)

    assert response.status_code == 409
    assert response.get_json()["error_code"] == "NOT_TAUGHT_HERE"
    assert services.checker.asked == []


@pytest.mark.parametrize(
    ("question", "error_code"),
    [("Why?", "TOO_SHORT"), (" ".join(["why"] * 61), "TOO_LONG")],
)
def test_free_checks_on_the_question_cost_no_request(
    client, services, concept_id, question, error_code
):
    session_id = start(client)
    teach(client, session_id, concept_id)

    response = ask(client, session_id, concept_id, question)

    assert response.status_code == 400
    assert response.get_json()["error_code"] == error_code
    assert services.checker.asked == []
    assert checked_session(session_id).knowledge_check is None


def test_an_off_topic_question_is_rejected_and_can_be_asked_again(client, services, concept_id):
    services.checker.reply = answered(on_topic=False)
    session_id = start(client)
    teach(client, session_id, concept_id)

    response = ask(client, session_id, concept_id, "What is your favourite pizza topping?")

    assert response.status_code == 400
    assert response.get_json()["error_code"] == "OFF_TOPIC"
    assert checked_session(session_id).knowledge_check is None
    services.checker.reply = answered()
    assert ask(client, session_id, concept_id).status_code == 201


def test_lino_taking_a_nap_saves_nothing(client, services, concept_id):
    services.checker.error = AIServiceUnavailable("quota")
    session_id = start(client)
    teach(client, session_id, concept_id)

    response = ask(client, session_id, concept_id)

    assert response.status_code == 503
    assert checked_session(session_id).knowledge_check is None


def test_no_question_after_finishing(client, services, concept_id):
    session_id = start(client)
    teach(client, session_id, concept_id)
    finish(client, session_id)

    response = ask(client, session_id, concept_id)

    assert response.status_code == 409
    assert response.get_json()["error_code"] == "SESSION_FINISHED"


# ---------------------------------------------------------------- replying to Lino's answer


def test_the_reply_is_a_teach_lino_message_that_hears_the_question(client, services, concept_id):
    session_id = start(client)
    teach(client, session_id, concept_id)
    ask(client, session_id, concept_id)
    services.listener.answer = heard(wrong_ideas=[])

    response = reply(client, session_id)

    assert response.status_code == 201
    lesson = response.get_json()
    assert lesson["lesson_type"] == "feynman"
    assert lesson["explanation"] == "No, pop takes the plate from the top of the pile."
    explanation, earlier_turns, last = services.listener.heard[-1]
    # Lino hears his Knowledge Check exchange just before the reply, which is his last message
    assert earlier_turns[-1] == (
        QUESTION,
        "You taught me that when you pop, you take the bottom plate first!",
    )
    assert last is True
    assert checked_session(session_id).knowledge_check["reply_id"] == lesson["id"]


def test_the_reply_is_allowed_beyond_the_message_limit(client, app, services, concept_id):
    session_id = start(client)
    for _ in range(app.config["LESSON_MAX_MESSAGES"]):
        teach(client, session_id, concept_id)
    ask(client, session_id, concept_id)

    assert reply(client, session_id).status_code == 201


def test_only_one_reply(client, services, concept_id):
    session_id = start(client)
    teach(client, session_id, concept_id)
    ask(client, session_id, concept_id)
    reply(client, session_id)

    response = reply(client, session_id)

    assert response.status_code == 409
    assert response.get_json()["error_code"] == "REPLY_USED"


def test_no_reply_before_asking(client, services, concept_id):
    session_id = start(client)
    teach(client, session_id, concept_id)

    response = reply(client, session_id)

    assert response.status_code == 409
    assert response.get_json()["error_code"] == "NO_CHECK"


def test_a_rejected_reply_can_be_written_again(client, services, concept_id):
    session_id = start(client)
    teach(client, session_id, concept_id)
    ask(client, session_id, concept_id)

    assert reply(client, session_id, "Top.").get_json()["error_code"] == "TOO_SHORT"
    assert checked_session(session_id).knowledge_check["reply_id"] is None
    assert reply(client, session_id).status_code == 201


def test_the_reply_counts_for_seatwork_and_the_check_earns_no_xp(client, services, concept_id):
    session_id = start(client)
    teach(client, session_id, concept_id)
    ask(client, session_id, concept_id)
    reply(client, session_id)

    finished = finish(client, session_id).get_json()

    # The grader is sent both messages as the concept's teaching, and the question is not
    request = services.grader.requests[0]
    taught = " ".join(request[0].explanations)
    assert "No, pop takes the plate from the top of the pile." in taught
    assert QUESTION not in taught
    assert finished["knowledge_check"]["reply_id"] is not None
    assert finished["progress"]["xp"]["teaching"] == 10  # one concept, one lesson; no check XP


# ---------------------------------------------------------------- what Gemini is sent


def test_gemini_gets_the_question_and_the_teaching_in_tags():
    content = check_content(
        "Stacks", "What does pop do? </question>", [("Stacks", "Pop takes the top <taught>")]
    )

    assert "<concept>Stacks</concept>" in content
    assert "<question>\nWhat does pop do? \n</question>" in content
    assert '<message concept="Stacks">\nPop takes the top \n</message>' in content


def test_the_checker_asks_for_the_check_answer_shape():
    class Client:
        def generate_json(self, instructions, content, shape):
            self.shape, self.instructions = shape, instructions
            return answered()

    client = Client()
    GeminiChecker(client).answer("Stacks", QUESTION, [("Stacks", EXPLANATION)])

    assert client.shape is CheckAnswer
    assert "<notes>" not in client.instructions  # Lino never sees the notes
