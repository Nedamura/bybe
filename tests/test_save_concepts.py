"""Tests for saving a module with its concepts: POST /api/modules with "concepts" (DEC-021)."""

import pytest

from bybe.extensions import db
from bybe.models import Concept
from conftest import sign_up_and_in

MODULES_URL = "/api/modules"

CONTENT = (
    "Primary keys\nA primary key identifies each row.\n\n"
    "Foreign keys\nA foreign key points to a primary key.\n\n"
    "Back to primary keys\nA primary key is never empty."
)

PRIMARY_KEYS = {
    "title": "Primary keys",
    "content": (
        "Primary keys\nA primary key identifies each row.\n\n"
        "Back to primary keys\nA primary key is never empty."
    ),
    "key_terms": ["primary key"],
}

FOREIGN_KEYS = {
    "title": "Foreign keys",
    "content": "Foreign keys\nA foreign key points to a primary key.",
    "key_terms": ["foreign key"],
}


def save(client, concepts, content=CONTENT):
    return client.post(
        MODULES_URL, json={"title": "Database keys", "content": content, "concepts": concepts}
    )


def saved_nothing(client):
    return (
        client.get(MODULES_URL).get_json()["modules"] == []
        and db.session.scalars(db.select(Concept)).all() == []
    )


def test_saves_the_module_with_its_concepts_in_order(client):
    response = save(client, [PRIMARY_KEYS, FOREIGN_KEYS])

    assert response.status_code == 201
    concepts = response.get_json()["concepts"]
    assert [(c["position"], c["title"]) for c in concepts] == [
        (1, "Primary keys"),
        (2, "Foreign keys"),
    ]
    assert concepts[0]["content"] == PRIMARY_KEYS["content"]
    assert concepts[0]["key_terms"] == ["primary key"]

    module_id = response.get_json()["id"]
    shown = client.get(f"{MODULES_URL}/{module_id}").get_json()["concepts"]
    # The module page also gets each concept's reading version, for its pop-up (DEC-041)
    assert [{key: value for key, value in c.items() if key != "reading"} for c in shown] == concepts


def test_titles_and_key_terms_are_trimmed(client):
    concept = dict(FOREIGN_KEYS, title="  Foreign keys  ", key_terms=["  foreign key "])

    concepts = save(client, [concept]).get_json()["concepts"]

    assert concepts[0]["title"] == "Foreign keys"
    assert concepts[0]["key_terms"] == ["foreign key"]


def test_a_module_can_still_be_saved_without_concepts(client):
    response = client.post(MODULES_URL, json={"title": "Database keys", "content": CONTENT})

    assert response.status_code == 201
    assert response.get_json()["concepts"] == []


def test_rejects_a_concept_with_invented_text_and_saves_nothing(client):
    invented = dict(FOREIGN_KEYS, content="Foreign keys are sorted alphabetically.")

    response = save(client, [PRIMARY_KEYS, invented])

    assert response.status_code == 400
    assert "Concept 2" in response.get_json()["errors"]["concepts"]
    assert saved_nothing(client)


def test_rejects_a_key_term_that_is_not_in_its_concept(client):
    wrong_term = dict(FOREIGN_KEYS, key_terms=["foreign key", "index"])

    response = save(client, [wrong_term])

    assert response.status_code == 400
    assert "index" in response.get_json()["errors"]["concepts"]
    assert saved_nothing(client)


@pytest.mark.parametrize(
    "concepts, message",
    [
        ("not a list", "Concepts must be a list."),
        (["not an object"], "Concept 1 must be an object."),
        ([dict(FOREIGN_KEYS, title="  ")], "Concept 1 needs a title."),
        (
            [dict(FOREIGN_KEYS, title="a" * 201)],
            "Concept 1's title must be 200 characters or fewer.",
        ),
        ([dict(FOREIGN_KEYS, content=None)], "Concept 1 needs content."),
        (
            [dict(FOREIGN_KEYS, key_terms="foreign key")],
            "Concept 1's key terms must be a list of text.",
        ),
        ([FOREIGN_KEYS] * 31, "A module can have at most 30 concepts."),
    ],
    ids=[
        "not-a-list",
        "not-an-object",
        "no-title",
        "long-title",
        "no-content",
        "bad-key-terms",
        "too-many",
    ],
)
def test_rejects_concepts_in_the_wrong_shape(client, concepts, message):
    response = save(client, concepts)

    assert response.status_code == 400
    assert response.get_json()["errors"]["concepts"] == message
    assert saved_nothing(client)


def test_an_analyzed_preview_can_be_saved_as_it_is(client):
    page = (
        "Primary Keys\n"
        "A primary key is a column that uniquely identifies each row in a database table.\n"
        "A foreign key in another table refers to that primary key and links the two tables.\n"
        "SQL queries use a join to combine rows from related tables in a relational database.\n"
        "An index on the primary key lets the database find a row quickly.\n"
        "Normalization removes repeated data so that each fact is stored only once."
    )
    preview = client.post("/api/modules/analyze", json={"text": "\n\n".join([page] * 3)}).get_json()

    response = client.post(
        MODULES_URL,
        json={
            "title": preview["suggested_title"] or "My module",
            "content": preview["text"],
            "concepts": [
                {"title": c["title"], "content": c["content"], "key_terms": c["key_terms"]}
                for c in preview["concepts"]
            ],
        },
    )

    assert response.status_code == 201
    assert len(response.get_json()["concepts"]) == len(preview["concepts"])


@pytest.mark.mysql
def test_saving_concepts_works_in_mysql(mysql_app):
    client = sign_up_and_in(mysql_app, "tester")

    response = save(client, [PRIMARY_KEYS, FOREIGN_KEYS])

    assert response.status_code == 201
    module_id = response.get_json()["id"]
    concepts = client.get(f"{MODULES_URL}/{module_id}").get_json()["concepts"]
    assert [c["title"] for c in concepts] == ["Primary keys", "Foreign keys"]
