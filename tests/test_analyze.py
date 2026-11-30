"""Tests for POST /api/modules/analyze. Tests have no Gemini key, so the offline fallbacks run."""

import io

import pymupdf

from bybe.importing.module_importer import ModuleImporter

ANALYZE_URL = "/api/modules/analyze"

CS_PAGE = (
    "Primary Keys\n"
    "A primary key is a column that uniquely identifies each row in a database table.\n"
    "A foreign key in another table refers to that primary key and links the two tables.\n"
    "SQL queries use a join to combine rows from related tables in a relational database.\n"
    "An index on the primary key lets the database find a row quickly.\n"
    "Normalization removes repeated data so that each fact is stored only once."
)

OFF_TOPIC_TEXT = " ".join(
    ["Knead the dough for ten minutes, then let it rise in a warm place for an hour."] * 10
)


def make_pdf(page_texts):
    """Build a PDF in memory, one page per text, and return its bytes."""
    document = pymupdf.open()
    for text in page_texts:
        page = document.new_page()
        page.insert_textbox(pymupdf.Rect(72, 72, 540, 770), text)
    data = document.tobytes()
    document.close()
    return data


def upload(client, data, filename):
    return client.post(
        ANALYZE_URL,
        data={"file": (io.BytesIO(data), filename)},
        content_type="multipart/form-data",
    )


def test_analyze_pasted_cs_text_returns_a_concept_preview(client):
    text = "\n\n".join([CS_PAGE] * 3)

    response = client.post(ANALYZE_URL, json={"text": text})

    assert response.status_code == 200
    data = response.get_json()
    assert data["source"] == "text"
    assert data["filename"] is None
    assert data["text"] == text
    assert data["domain"]["checked_by"] == "keyword"
    assert data["offline_mode"] is True
    assert data["concepts"][0]["position"] == 1
    assert data["concepts"][0]["title"] == "Primary Keys"
    assert "primary key" in data["concepts"][0]["key_terms"]
    assert all(concept["content"] in text for concept in data["concepts"])


def test_analyze_pdf_upload_uses_the_file_name_as_the_offline_title(client):
    response = upload(client, make_pdf([CS_PAGE, CS_PAGE]), "Week-4_Database-Keys.pdf")

    assert response.status_code == 200
    data = response.get_json()
    assert data["source"] == "pdf"
    assert data["filename"] == "Week-4_Database-Keys.pdf"
    assert data["suggested_title"] == "Week 4 Database Keys"
    assert data["concepts"][0]["pages"] == [1, 2]


def test_analyze_rejects_off_topic_material(client):
    response = client.post(ANALYZE_URL, json={"text": OFF_TOPIC_TEXT})

    assert response.status_code == 400
    assert response.get_json()["error_code"] == "OFF_TOPIC"


def test_analyze_rejects_too_few_words(client):
    response = client.post(ANALYZE_URL, json={"text": "A primary key identifies rows."})

    assert response.status_code == 400
    assert response.get_json()["error_code"] == "TOO_FEW_WORDS"


def test_analyze_without_material_returns_400(client):
    response = client.post(ANALYZE_URL)

    assert response.status_code == 400
    assert response.get_json()["error_code"] == "NO_MATERIAL"


def test_analyze_saves_nothing(client):
    client.post(ANALYZE_URL, json={"text": "\n\n".join([CS_PAGE] * 3)})

    assert client.get("/api/modules").get_json()["modules"] == []


def test_the_app_builds_one_module_importer(app):
    assert isinstance(app.extensions["module_importer"], ModuleImporter)


class NothingToTeachSplitter:
    """Stands in for the splitter when every part of the notes only asks or lists (DEC-034)."""

    def split(self, pages, bookmarks):
        from bybe.importing.exceptions import NothingToTeach

        raise NothingToTeach("NOTHING_TO_TEACH", "Lino couldn't find anything to learn.")


def test_analyze_says_when_the_notes_have_nothing_to_teach(app, client):
    app.extensions["module_importer"].segmenter = NothingToTeachSplitter()

    response = client.post(ANALYZE_URL, json={"text": "\n\n".join([CS_PAGE] * 3)})

    assert response.status_code == 400
    assert response.get_json() == {
        "error_code": "NOTHING_TO_TEACH",
        "error": "Lino couldn't find anything to learn.",
    }
