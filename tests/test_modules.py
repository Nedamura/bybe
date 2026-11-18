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