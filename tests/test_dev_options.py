"""Tests for the dev options (/devoptions): forcing a detour on a concept, only while the server
runs in debug mode (a local `flask run`).

Gemini is replaced by fakes (the helpers from test_sessions.py and test_tries.py).
"""

import pytest
from test_sessions import NOTES, FakeGrader, FakeListener, FakeQuestionWriter, heard, start, teach
from test_tries import FakeTrier

from bybe.extensions import db
from bybe.lessons.teaching import LessonServices
from bybe.models import Concept, StudyModule
from conftest import put_in_pool

SESSIONS_URL = "/api/sessions"


@pytest.fixture
def services(app):
    # Lino doesn't need anything: no detour would come by itself
    listener = FakeListener(heard(wrong_ideas=[], topics=[{"topic": "stack", "state": "not_yet"}]))
    fakes = LessonServices(listener, FakeQuestionWriter(), FakeGrader(), trier=FakeTrier())
    app.extensions["lesson_services"] = fakes
    return fakes


@pytest.fixture
def debug(app):
    """The server runs in debug mode, as a local `flask run` does."""
    app.debug = True
    yield
    app.debug = False


@pytest.fixture
def concept_id(client):
    module = StudyModule(user_id=client.user.id, title="Data structures", content=NOTES)
    module.concepts.append(Concept(position=1, title="Stacks", content=NOTES, key_terms=["stack"]))
    db.session.add(module)
    db.session.commit()
    put_in_pool(module)
    return module.concepts[0].id


def force(client, session_id, concept_id, kind, **extra):
    body = {"concept_id": concept_id, "kind": kind, **extra}
    return client.post(f"{SESSIONS_URL}/{session_id}/dev/detour", json=body)


def test_the_dev_options_dont_exist_outside_debug_mode(client, services, concept_id):
    session_id = start(client)
    teach(client, session_id, concept_id)

    response = force(client, session_id, concept_id, "analogy")

    assert response.status_code == 404
    lesson = client.get(f"{SESSIONS_URL}/{session_id}").get_json()["lessons"][0]
    assert "dev_detour" not in lesson["needs"]


def test_a_forced_detour_starts_whatever_lino_s_state(client, services, concept_id, debug):
    session_id = start(client)
    assert teach(client, session_id, concept_id).get_json()["detour"] is None

    response = force(client, session_id, concept_id, "jargon", term="pop")

    assert response.status_code == 200
    detour = response.get_json()["detour"]
    assert detour["kind"] == "jargon"
    assert detour["term"] == "pop"
    assert detour["started"] is False
    assert '"pop"' in detour["line"]
    session = client.get(f"{SESSIONS_URL}/{session_id}").get_json()
    assert session["detours"][str(concept_id)]["term"] == "pop"


def test_a_forced_try_asks_gemini_for_the_chosen_format(client, services, concept_id, debug):
    session_id = start(client)
    teach(client, session_id, concept_id)
    force(client, session_id, concept_id, "tries_it", format="flowchart")

    response = client.post(f"{SESSIONS_URL}/{session_id}/tries", json={"concept_id": concept_id})

    assert response.status_code == 201
    assert services.trier.preferred == ["flowchart"]


def test_forced_detours_ignore_the_limits(client, services, concept_id, debug):
    session_id = start(client)
    teach(client, session_id, concept_id)
    force(client, session_id, concept_id, "tries_it")
    client.post(f"{SESSIONS_URL}/{session_id}/tries", json={"concept_id": concept_id})
    teach(client, session_id, concept_id)

    # A second Lino Tries It on the same concept, normally once per session
    again = force(client, session_id, concept_id, "tries_it").get_json()["detour"]

    assert again["kind"] == "tries_it"


def test_something_new_ends_a_forced_detour(client, services, concept_id, debug):
    session_id = start(client)
    teach(client, session_id, concept_id)
    force(client, session_id, concept_id, "analogy")

    lesson = teach(client, session_id, concept_id).get_json()

    assert lesson["detour"] is None  # a new message: Lino's own state decides again


def test_skipping_a_forced_detour_ends_it(client, services, concept_id, debug):
    session_id = start(client)
    teach(client, session_id, concept_id)
    force(client, session_id, concept_id, "analogy")

    response = client.post(f"{SESSIONS_URL}/{session_id}/detours/skip", json={"concept_id": concept_id})

    assert response.get_json() == {"detour": None}


@pytest.mark.parametrize(
    "body",
    [{"kind": "poem"}, {"kind": "jargon"}, {"kind": "jargon", "term": "  "}, {"kind": "tries_it", "format": "poem"}],
)
def test_a_bad_request_is_refused(client, services, concept_id, debug, body):
    session_id = start(client)
    teach(client, session_id, concept_id)

    response = client.post(
        f"{SESSIONS_URL}/{session_id}/dev/detour", json={"concept_id": concept_id, **body}
    )

    assert response.status_code == 400
    assert response.get_json()["error_code"] == "BAD_DETOUR"


def test_a_message_comes_first(client, services, concept_id, debug):
    session_id = start(client)

    response = force(client, session_id, concept_id, "analogy")

    assert response.status_code == 400
    assert response.get_json()["error_code"] == "NO_MESSAGES"


def test_a_try_right_after_one_that_didnt_fit_is_its_own_detour(client, services, concept_id, debug):
    session_id = start(client)
    teach(client, session_id, concept_id)
    services.trier.reply = services.trier.reply.model_copy(update={"fits": False})
    force(client, session_id, concept_id, "tries_it")
    client.post(f"{SESSIONS_URL}/{session_id}/tries", json={"concept_id": concept_id})
    services.trier.reply = services.trier.reply.model_copy(update={"fits": True})
    force(client, session_id, concept_id, "tries_it", format="code")

    data = client.post(f"{SESSIONS_URL}/{session_id}/tries", json={"concept_id": concept_id}).get_json()

    # still waiting for the student's pick: one try, not two tries counted together
    assert data["detour"]["kind"] == "tries_it"
    assert data["detour"]["started"] is True
