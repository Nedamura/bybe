"""Tests that students must sign in and only ever see their own modules and sessions (step 5.1)."""

import pytest

from bybe.extensions import db
from bybe.models import Concept, StudyModule, TeachingSession

CONTENT = "A stack is a collection where the last item added is the first one removed."


@pytest.fixture
def other_students_module(signed_in_client):
    """A module and a session belonging to another student, "bea"."""
    bea = signed_in_client("bea")
    module = StudyModule(user_id=bea.user.id, title="Bea's stacks", content=CONTENT)
    module.concepts.append(Concept(position=1, title="Stacks", content=CONTENT))
    session = TeachingSession(user_id=bea.user.id)
    db.session.add_all([module, session])
    db.session.commit()
    return module, session


@pytest.mark.parametrize(
    "method, path",
    [
        ("get", "/api/modules"),
        ("post", "/api/modules"),
        ("get", "/api/modules/1"),
        ("post", "/api/modules/extract"),
        ("post", "/api/modules/analyze"),
        ("post", "/api/sessions"),
        ("get", "/api/sessions/1"),
        ("post", "/api/sessions/1/lessons"),
        ("post", "/api/sessions/1/finish"),
    ],
)
def test_every_module_and_session_endpoint_needs_sign_in(anonymous_client, method, path):
    response = getattr(anonymous_client, method)(path)

    assert response.status_code == 401
    assert response.get_json()["error_code"] == "NOT_SIGNED_IN"


def test_the_health_check_stays_public(anonymous_client):
    assert anonymous_client.get("/health").status_code == 200


def test_a_new_module_belongs_to_whoever_created_it(client):
    response = client.post("/api/modules", json={"title": "Stacks", "content": CONTENT})

    module = db.session.get(StudyModule, response.get_json()["id"])
    assert module.user_id == client.user.id


def test_students_only_list_their_own_modules(client, other_students_module):
    client.post("/api/modules", json={"title": "My stacks", "content": CONTENT})

    titles = [module["title"] for module in client.get("/api/modules").get_json()["modules"]]

    assert titles == ["My stacks"]


def test_another_students_module_is_not_found(client, other_students_module):
    module, _ = other_students_module

    response = client.get(f"/api/modules/{module.id}")

    assert response.status_code == 404


def test_another_students_session_is_not_found(client, other_students_module):
    _, session = other_students_module

    for response in (
        client.get(f"/api/sessions/{session.id}"),
        client.post(f"/api/sessions/{session.id}/lessons", json={}),
        client.post(f"/api/sessions/{session.id}/finish"),
    ):
        assert response.status_code == 404
        assert response.get_json()["error_code"] == "SESSION_NOT_FOUND"


def test_another_students_concept_cannot_be_taught(client, other_students_module):
    module, _ = other_students_module
    session_id = client.post("/api/sessions").get_json()["id"]

    response = client.post(
        f"/api/sessions/{session_id}/lessons",
        json={"concept_id": module.concepts[0].id, "explanation": "A stack is a pile of plates."},
    )

    assert response.status_code == 404
    assert response.get_json()["error_code"] == "CONCEPT_NOT_FOUND"


def test_a_new_session_belongs_to_whoever_started_it(client):
    session_id = client.post("/api/sessions").get_json()["id"]

    assert db.session.get(TeachingSession, session_id).user_id == client.user.id


def test_ownerless_data_from_before_accounts_is_hidden(client):
    old = StudyModule(title="Saved before accounts", content=CONTENT)  # no owner
    db.session.add(old)
    db.session.commit()

    assert client.get("/api/modules").get_json()["modules"] == []
    assert client.get(f"/api/modules/{old.id}").status_code == 404
