import io

import pymupdf

EXTRACT_URL = "/api/modules/extract"

# 6 lines of 10 words = 60 words per page
SIXTY_WORDS = "\n".join(["one two three four five six seven eight nine ten"] * 6)


def make_pdf(page_texts):
    """Build a PDF in memory, one page per text, and return its bytes."""
    document = pymupdf.open()
    for text in page_texts:
        page = document.new_page()
        page.insert_text((72, 72), text)
    data = document.tobytes()
    document.close()
    return data


def upload(client, data, filename="notes.pdf"):
    """POST a file to the extract endpoint, like a browser upload form."""
    return client.post(
        EXTRACT_URL,
        data={"file": (io.BytesIO(data), filename)},
        content_type="multipart/form-data",
    )


def test_extract_pdf_returns_preview(client):
    response = upload(client, make_pdf([SIXTY_WORDS, SIXTY_WORDS]))

    assert response.status_code == 200
    data = response.get_json()
    assert data["source"] == "pdf"
    assert data["filename"] == "notes.pdf"
    assert data["page_count"] == 2
    assert data["word_count"] == 120
    assert [page["number"] for page in data["pages"]] == [1, 2]


def test_extract_pasted_text_returns_preview(client):
    response = client.post(EXTRACT_URL, json={"text": "word " * 150})

    assert response.status_code == 200
    data = response.get_json()
    assert data["source"] == "text"
    assert data["page_count"] is None
    assert data["pages"] == []
    assert data["word_count"] == 150


def test_extract_rejects_upload_that_is_not_a_pdf(client):
    response = upload(client, b"hello, I am a text file")

    assert response.status_code == 400
    assert response.get_json()["error_code"] == "NOT_A_PDF"


def test_extract_rejects_pdf_with_too_few_words(client):
    response = upload(client, make_pdf(["Only a few words here"]))

    assert response.status_code == 400
    assert response.get_json()["error_code"] == "TOO_FEW_WORDS"


def test_extract_rejects_short_pasted_text(client):
    response = client.post(EXTRACT_URL, json={"text": "too short"})

    assert response.status_code == 400
    assert response.get_json()["error_code"] == "TOO_FEW_WORDS"


def test_extract_without_file_or_text_returns_400(client):
    response = client.post(EXTRACT_URL)

    assert response.status_code == 400
    assert response.get_json()["error_code"] == "NO_MATERIAL"


def test_extract_rejects_oversized_upload_with_json_413(app, client):
    app.config["MAX_CONTENT_LENGTH"] = 1000

    response = upload(client, b"%PDF-" + b"x" * 2000)

    assert response.status_code == 413
    assert response.get_json()["error_code"] == "FILE_TOO_LARGE"


def test_extract_saves_nothing(client):
    upload(client, make_pdf([SIXTY_WORDS, SIXTY_WORDS]))

    assert client.get("/api/modules").get_json()["modules"] == []
