import pytest

from bybe.extensions import db
from bybe.models import Concept
from conftest import sign_up_and_in


def create_module(client, **overrides):
    """POST a study module. Any keyword arguments replace the default fields."""
    payload = {
        "title": "Recursion",
        "content": "A function that calls itself until it reaches a base case.",
    }
    payload.update(overrides)
    return client.post("/api/modules", json=payload)


def test_create_module_returns_201_and_the_module(client):
    response = create_module(client, description="Intro topic")

    assert response.status_code == 201
    data = response.get_json()
    assert data["title"] == "Recursion"
    assert data["description"] == "Intro topic"
    assert data["content"].startswith("A function")
    assert data["created_at"].endswith("Z")
    assert data["concepts"] == []


def test_create_module_requires_title(client):
    response = client.post("/api/modules", json={"content": "Some content"})

    assert response.status_code == 400
    assert "title" in response.get_json()["errors"]

    # Nothing should have been saved
    assert client.get("/api/modules").get_json()["modules"] == []


def test_create_module_requires_content(client):
    response = client.post("/api/modules", json={"title": "Recursion"})

    assert response.status_code == 400
    assert "content" in response.get_json()["errors"]


def test_create_module_rejects_long_title(client):
    response = create_module(client, title="a" * 201)

    assert response.status_code == 400
    assert "title" in response.get_json()["errors"]


def test_create_module_without_json_body_returns_400(client):
    response = client.post("/api/modules")

    assert response.status_code == 400
    errors = response.get_json()["errors"]
    assert "title" in errors
    assert "content" in errors


def test_get_module_returns_the_module(client):
    created = create_module(client).get_json()

    response = client.get(f"/api/modules/{created['id']}")

    assert response.status_code == 200
    assert response.get_json() == created


def test_get_missing_module_returns_404(client):
    response = client.get("/api/modules/999")

    assert response.status_code == 404
    assert response.get_json() == {"error": "Study module not found."}


def test_list_modules_returns_all_modules(client):
    create_module(client, title="First")
    create_module(client, title="Second")

    response = client.get("/api/modules")

    assert response.status_code == 200
    titles = [module["title"] for module in response.get_json()["modules"]]
    assert titles == ["First", "Second"]


def add_concepts(module_id, titles):
    """Save one concept per title to the module, in order. The API can't save concepts until step 3.7."""
    for position, title in enumerate(titles, start=1):
        db.session.add(Concept(
            study_module_id=module_id,
            position=position,
            title=title,
            content=f"Text about {title.lower()}.",
            key_terms=[title.lower()],
        ))
    db.session.commit()


def test_get_module_includes_its_concepts_in_order(client):
    created = create_module(client).get_json()
    add_concepts(created["id"], ["Base case", "Recursive case"])

    response = client.get(f"/api/modules/{created['id']}")

    concepts = response.get_json()["concepts"]
    assert [concept["title"] for concept in concepts] == ["Base case", "Recursive case"]
    assert concepts[0]["position"] == 1
    assert concepts[0]["content"] == "Text about base case."
    assert concepts[0]["key_terms"] == ["base case"]


def test_list_modules_counts_concepts_without_sending_them(client):
    first = create_module(client, title="First").get_json()
    create_module(client, title="Second")
    add_concepts(first["id"], ["Base case", "Recursive case"])

    modules = client.get("/api/modules").get_json()["modules"]

    assert [module["concept_count"] for module in modules] == [2, 0]
    assert all("concepts" not in module for module in modules)


def untick_first_concept(module_id):
    concept = db.session.scalars(
        db.select(Concept).where(Concept.study_module_id == module_id).order_by(Concept.position)
    ).first()
    concept.included = False
    db.session.commit()


def test_list_modules_counts_ticked_concepts(client):
    first = create_module(client, title="First").get_json()
    create_module(client, title="Second")
    add_concepts(first["id"], ["Base case", "Recursive case"])
    untick_first_concept(first["id"])

    modules = client.get("/api/modules").get_json()["modules"]

    assert [module["included_count"] for module in modules] == [1, 0]


@pytest.mark.mysql
def test_list_modules_counts_concepts_in_mysql(mysql_app):
    client = sign_up_and_in(mysql_app, "tester")
    first = create_module(client, title="First").get_json()
    create_module(client, title="Second")
    add_concepts(first["id"], ["Base case", "Recursive case"])
    untick_first_concept(first["id"])

    modules = client.get("/api/modules").get_json()["modules"]

    assert [module["concept_count"] for module in modules] == [2, 0]
    assert [module["included_count"] for module in modules] == [1, 0]