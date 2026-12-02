"""Tests for Jargon Buster through the session endpoints: a detour inside the Teach Lino chat
(DEC-042, DEC-043; steps 6.1 and 6.6).

Gemini is replaced by fakes (the helpers from test_sessions.py, plus a fake Jargon Buster).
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
from bybe.ai.gemini_jargon import JargonAnswer
from bybe.extensions import db
from bybe.lessons.teaching import LessonServices
from bybe.models import Concept, ConceptProgress, StudyModule
from bybe.routes.pages import lino_notes
from conftest import put_in_pool

SESSIONS_URL = "/api/sessions"
LIFO_EXPLANATION = "A stack follows LIFO, so you push plates onto the top and pop them off the top."
BUSTED = "LIFO means the last plate you put on is the first plate you take off."
# The concept's notes name LIFO, so it is a term worth a detour (DEC-043 item 2)
LIFO_NOTES = NOTES + "\nStacks follow LIFO: last in, first out."


def flags_lifo(**changes):
    """Lino heard the explanation, with no wrong idea, but didn't understand "LIFO"."""
    return heard(wrong_ideas=[], unexplained_terms=["LIFO"], lino_reaction="LIFO? Hmm!", **changes)


def busted(**changes):
    fields = {
        "in_english": True,
        "on_topic": True,
        "explains_term": True,
        "wrong_ideas": [],
        "unexplained_terms": [],
        "lino_reaction": "So the last plate on is the first plate off!",
        "what_lino_understood": "LIFO means the last thing put in is the first taken out.",
    }
    fields.update(changes)
    return JargonAnswer(**fields)


class FakeBuster:
    def __init__(self, answer=None, error=None):
        self.answer, self.error, self.sent = answer or busted(), error, []

    def bust(self, concept_title, concept_text, term, explanation):
        self.sent.append((term, explanation))
        if self.error:
            raise self.error
        return self.answer


@pytest.fixture
def services(app):
    fakes = LessonServices(
        FakeListener(flags_lifo()), FakeQuestionWriter(), FakeGrader(), jargon_buster=FakeBuster()
    )
    app.extensions["lesson_services"] = fakes
    return fakes


@pytest.fixture
def concept_id(client):
    module = StudyModule(user_id=client.user.id, title="Data structures", content=LIFO_NOTES)
    module.concepts.append(
        Concept(position=1, title="Stacks", content=LIFO_NOTES, key_terms=["stack"])
    )
    db.session.add(module)
    db.session.commit()
    put_in_pool(module)
    return module.concepts[0].id


def bust(client, session_id, concept_id, explanation=BUSTED, **extra):
    body = {"concept_id": concept_id, "lesson_type": "jargon", "explanation": explanation, **extra}
    return client.post(f"{SESSIONS_URL}/{session_id}/lessons", json=body)


def skip(client, session_id, concept_id):
    body = {"concept_id": concept_id}
    return client.post(f"{SESSIONS_URL}/{session_id}/detours/skip", json=body)


# ---------------------------------------------------------------- Lino leads into it


def test_a_term_lino_didnt_understand_starts_jargon_buster(client, services, concept_id):
    session_id = start(client)

    lesson = teach(client, session_id, concept_id, LIFO_EXPLANATION).get_json()

    detour = lesson["detour"]
    assert detour["kind"] == "jargon"
    assert detour["term"] == "LIFO"
    assert detour["started"] is False
    assert '"LIFO"' in detour["line"]  # Lino leads into it in his own words
    assert detour["tries_left"] == 3
    session = client.get(f"{SESSIONS_URL}/{session_id}").get_json()
    assert session["detours"] == {str(concept_id): detour}  # a reopened page goes on there


def test_a_word_that_isnt_a_term_of_the_concept_starts_nothing(client, services, concept_id):
    services.listener.answer = heard(wrong_ideas=[], unexplained_terms=["cafeteria"])
    session_id = start(client)

    text = "A stack is like plates in the cafeteria, you push them on the top and pop them off."
    lesson = teach(client, session_id, concept_id, text).get_json()

    assert lesson["detour"] is None


def test_no_detour_while_lino_believes_a_wrong_idea(client, services, concept_id):
    services.listener.answer = heard(unexplained_terms=["LIFO"])  # with the wrong idea about pop
    session_id = start(client)

    lesson = teach(client, session_id, concept_id, f"{EXPLANATION} It follows LIFO.").get_json()

    assert lesson["needs"]["wrong_ideas"]  # verified: the student said it
    assert lesson["detour"] is None
    assert bust(client, session_id, concept_id).status_code == 409
    assert services.jargon_buster.sent == []


# ---------------------------------------------------------------- busting the word


def test_busting_the_word_saves_a_jargon_lesson_and_goes_back_to_the_chat(
    client, services, concept_id
):
    session_id = start(client)
    started = teach(client, session_id, concept_id, LIFO_EXPLANATION).get_json()["detour"]

    response = bust(client, session_id, concept_id, f"  {BUSTED}  ", term="something else")

    assert response.status_code == 201
    lesson = response.get_json()
    # the word is the one code chose, whatever the browser sends
    assert services.jargon_buster.sent == [("LIFO", BUSTED)]
    assert lesson["lesson_type"] == "jargon"
    assert lesson["explanation"] == BUSTED
    assert lesson["needs"]["term"] == "LIFO"
    assert lesson["needs"]["understood"] is True
    assert lesson["needs"]["lead"] == started["line"]  # kept for the chat's history
    assert lesson["detour"] is None  # busted: back to the chat
    assert lesson["messages_left"] == 3  # Jargon Buster doesn't use up Teach Lino messages
    assert [saved.lesson_type for saved in saved_lessons()] == ["feynman", "jargon"]


def test_without_a_detour_jargon_buster_is_refused_without_a_request(
    client, services, concept_id
):
    services.listener.answer = heard(wrong_ideas=[])  # no word Lino didn't understand
    session_id = start(client)
    teach(client, session_id, concept_id)

    response = bust(client, session_id, concept_id)

    assert response.status_code == 409
    assert response.get_json()["error_code"] == "NO_FOLLOW_UP"
    assert services.jargon_buster.sent == []


def test_jargon_buster_needs_teach_lino_first(client, services, concept_id):
    session_id = start(client)

    assert bust(client, session_id, concept_id).get_json()["error_code"] == "NO_FOLLOW_UP"


def test_a_word_not_understood_can_be_tried_again_until_tries_run_out(
    client, services, concept_id
):
    services.jargon_buster.answer = busted(explains_term=False, lino_reaction="But what is it?")
    session_id = start(client)
    teach(client, session_id, concept_id, LIFO_EXPLANATION)

    first = bust(client, session_id, concept_id).get_json()
    assert first["needs"]["understood"] is False
    assert first["detour"] == {
        "kind": "jargon", "term": "LIFO", "started": True, "line": "", "tries_left": 2,
    }
    assert "lead" not in bust(client, session_id, concept_id).get_json()["needs"]
    third = bust(client, session_id, concept_id).get_json()
    assert third["detour"] is None  # out of tries: Lino lets it go, back to the chat

    assert bust(client, session_id, concept_id).status_code == 409
    assert len(services.jargon_buster.sent) == 3


def test_a_word_in_the_explanation_of_another_leads_into_its_own_detour(
    client, services, concept_id
):
    services.jargon_buster.answer = busted(unexplained_terms=["undo"])
    session_id = start(client)
    teach(client, session_id, concept_id, LIFO_EXPLANATION)

    lesson = bust(client, session_id, concept_id, "LIFO is how undo works: last in, first out.")

    assert lesson.get_json()["detour"]["term"] == "undo"  # "undo" is in the notes too


def test_a_jargon_explanation_must_be_short(client, services, concept_id):
    session_id = start(client)
    teach(client, session_id, concept_id, LIFO_EXPLANATION)

    response = bust(client, session_id, concept_id, " ".join(["plates"] * 81))

    assert response.status_code == 400
    assert response.get_json()["error_code"] == "TOO_LONG"
    assert services.jargon_buster.sent == []


def test_lino_taking_a_nap_during_jargon_buster_saves_nothing(client, services, concept_id):
    services.jargon_buster.error = AIServiceUnavailable("quota")
    session_id = start(client)
    teach(client, session_id, concept_id, LIFO_EXPLANATION)

    response = bust(client, session_id, concept_id)

    assert response.status_code == 503
    assert [saved.lesson_type for saved in saved_lessons()] == ["feynman"]


# ---------------------------------------------------------------- "Skip this"


def test_skipping_goes_back_to_the_chat_and_the_word_isnt_asked_again(
    client, services, concept_id
):
    session_id = start(client)
    teach(client, session_id, concept_id, LIFO_EXPLANATION)

    response = skip(client, session_id, concept_id)

    assert response.status_code == 200
    assert response.get_json() == {"detour": None}
    skipped = saved_lessons()[0].needs["skipped"]
    assert skipped["kind"] == "jargon"
    assert skipped["term"] == "LIFO"
    assert '"LIFO"' in skipped["line"]
    # the chat goes on; LIFO again in a later message isn't asked about again
    assert teach(client, session_id, concept_id, LIFO_EXPLANATION).get_json()["detour"] is None


def test_nothing_to_skip_is_refused(client, services, concept_id):
    services.listener.answer = heard(wrong_ideas=[])
    session_id = start(client)
    teach(client, session_id, concept_id)

    response = skip(client, session_id, concept_id)

    assert response.status_code == 409
    assert response.get_json()["error_code"] == "NO_FOLLOW_UP"


def test_a_skipped_word_stays_in_lino_s_memory(client, services, concept_id):
    session_id = start(client)
    teach(client, session_id, concept_id, LIFO_EXPLANATION)
    skip(client, session_id, concept_id)
    services.listener.answer = heard(wrong_ideas=[])
    teach(client, session_id, concept_id, "And peek just looks at the top plate.")

    finish(client, session_id)

    memory = db.session.scalar(db.select(ConceptProgress))
    assert memory.open_needs["unexplained_terms"] == ["LIFO"]


# ---------------------------------------------------------------- the conversation goes on


def test_lino_hears_the_jargon_turn_and_the_topic_guide_carries_over(client, services, concept_id):
    services.listener.answer = flags_lifo(topics=[{"topic": "stack", "state": "explained"}])
    session_id = start(client)
    teach(client, session_id, concept_id, LIFO_EXPLANATION)
    bust(client, session_id, concept_id)
    services.listener.answer = heard(wrong_ideas=[])  # says nothing about the topic

    reply = teach(client, session_id, concept_id, "And peek just looks at the top plate.")

    earlier_turns = services.listener.heard[-1][1]
    assert earlier_turns[-1] == (BUSTED, "So the last plate on is the first plate off!")
    assert reply.get_json()["needs"]["topics"] == {"stack": "explained"}


def test_a_busted_word_is_not_left_in_lino_s_memory_or_notes(client, services, concept_id):
    session_id = start(client)
    teach(client, session_id, concept_id, LIFO_EXPLANATION)
    bust(client, session_id, concept_id)

    assert finish(client, session_id).status_code == 200

    memory = db.session.scalar(db.select(ConceptProgress))
    assert memory.open_needs["unexplained_terms"] == []
    teaching_session = saved_lessons()[0].teaching_session
    assert all(not note["words"] for note in lino_notes(teaching_session))
