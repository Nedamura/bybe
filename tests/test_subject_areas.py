"""Tests for subject areas: suggested at import, chosen when saving, changed later (step 5.5a)."""

import pytest
from test_gemini_domain_classifier import make_classifier
from test_module_importer import analyze

from bybe.ai.gemini_domain_classifier import DomainAnswer
from bybe.extensions import db
from bybe.importing.domain_classifier import KeywordDomainClassifier
from bybe.importing.module_importer import StudyMaterial
from bybe.importing.subject_areas import SUBJECT_AREAS, guess_subject_area, known_subject_area
from bybe.models import StudyModule, User

DATABASE_TEXT = "A database stores records in a table. A primary key identifies each record in SQL."


# ---------------------------------------------------------------- the list and the guess


def test_there_are_twelve_areas_with_a_fallback():
    assert len(SUBJECT_AREAS) == 12
    assert SUBJECT_AREAS[-1] == "General Computing"


@pytest.mark.parametrize(
    "text, area",
    [
        (DATABASE_TEXT, "Databases"),
        ("A class has methods; inheritance lets a class reuse another class.", "Programming"),
        ("A router forwards each packet across the network using TCP.", "Networking"),
        ("Computers are useful.", "General Computing"),
    ],
)
def test_guessing_an_area_from_keywords(text, area):
    assert guess_subject_area(text) == area


@pytest.mark.parametrize(
    "name, area",
    [
        ("Databases", "Databases"),
        ("  databases ", "Databases"),
        ("data structures &  algorithms", "Data Structures & Algorithms"),
        ("Cooking", None),
        (None, None),
        (3, None),
    ],
)
def test_matching_a_name_to_the_list(name, area):
    assert known_subject_area(name) == area


# ---------------------------------------------------------------- suggested at import


def test_the_keyword_check_suggests_an_area():
    result = KeywordDomainClassifier(min_distinct_terms=1, min_term_share=0).classify(DATABASE_TEXT)

    assert result.subject_area == "Databases"


def test_gemini_suggests_an_area_in_the_same_request():
    classifier, gemini = make_classifier(
        DomainAnswer(is_cs_it=True, reason="SQL.", subject_area="databases")
    )

    result = classifier.classify(DATABASE_TEXT)

    assert result.subject_area == "Databases"
    assert len(gemini.requests) == 1
    assert '"Web Development"' in gemini.requests[0]["instructions"]


def test_an_area_gemini_made_up_falls_back_to_the_keyword_guess():
    classifier, _ = make_classifier(DomainAnswer(is_cs_it=True, reason="SQL.", subject_area="Data"))

    assert classifier.classify(DATABASE_TEXT).subject_area == "Databases"


def test_the_import_preview_shows_the_suggested_area():
    preview, _ = analyze(StudyMaterial("text", None, ["A primary key identifies each row."]))

    assert preview["subject_area"] == "General Computing"  # the fake check's default


# ---------------------------------------------------------------- saved and changed


def save(client, **extra):
    body = {"title": "Week 4", "content": DATABASE_TEXT, **extra}
    return client.post("/api/modules", json=body)


def test_a_module_is_saved_with_its_area(client):
    response = save(client, subject_area=" databases")

    assert response.status_code == 201
    assert response.get_json()["subject_area"] == "Databases"


def test_a_module_without_an_area_is_general_computing(client):
    assert save(client).get_json()["subject_area"] == "General Computing"


def test_an_area_not_on_the_list_is_refused(client):
    response = save(client, subject_area="Cooking")

    assert response.status_code == 400
    assert response.get_json()["errors"]["subject_area"] == "Choose a subject area from the list."


def test_changing_a_modules_area(client):
    module_id = save(client).get_json()["id"]

    response = client.patch(f"/api/modules/{module_id}", json={"subject_area": "Networking"})

    assert response.status_code == 200
    assert response.get_json()["subject_area"] == "Networking"
    assert db.session.get(StudyModule, module_id).subject_area == "Networking"


def test_changing_to_an_unknown_area_is_refused(client):
    module_id = save(client).get_json()["id"]

    response = client.patch(f"/api/modules/{module_id}", json={"subject_area": "Cooking"})

    assert response.status_code == 400


def test_another_students_module_area_cannot_be_changed(client):
    other = User(username="other", password_hash="not a real hash")
    db.session.add(other)
    db.session.commit()
    module = StudyModule(user_id=other.id, title="Theirs", content=DATABASE_TEXT)
    db.session.add(module)
    db.session.commit()

    response = client.patch(f"/api/modules/{module.id}", json={"subject_area": "Networking"})

    assert response.status_code == 404


def test_each_subject_area_has_a_style_name_for_its_colour():
    from bybe.importing.subject_areas import SUBJECT_AREAS, area_slug

    assert area_slug("IT & Society") == "it-society"
    assert area_slug("Data Structures & Algorithms") == "data-structures-algorithms"
    assert area_slug(None) == "general-computing"
    assert len({area_slug(area) for area in SUBJECT_AREAS}) == len(SUBJECT_AREAS)  # all different


def test_every_subject_area_has_a_colour_in_the_stylesheet():
    from pathlib import Path

    from bybe.importing.subject_areas import GENERAL_COMPUTING, SUBJECT_AREAS, area_slug

    css = (Path(__file__).parent.parent / "bybe" / "static" / "css" / "bybe.css").read_text("utf-8")
    for area in SUBJECT_AREAS:
        if area != GENERAL_COMPUTING:  # General Computing uses the default colour
            assert f'[data-area="{area_slug(area)}"]' in css, area
