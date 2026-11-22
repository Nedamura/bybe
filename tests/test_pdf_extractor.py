import pymupdf
import pytest

from bybe.importing.exceptions import InvalidFileException
from bybe.importing.pdf_extractor import PdfExtractor


def make_pdf(page_texts, **save_options):
    """Build a PDF in memory, one page per text, and return its bytes."""
    document = pymupdf.open()
    for text in page_texts:
        page = document.new_page()
        page.insert_text((72, 72), text)
    data = document.tobytes(**save_options)
    document.close()
    return data


@pytest.fixture
def extractor():
    return PdfExtractor(max_bytes=5 * 1024 * 1024, max_pages=3)


def test_extracts_text_from_each_page(extractor):
    result = extractor.extract(make_pdf(["First page", "Second page"]))

    assert result.page_count == 2
    assert result.pages == ["First page", "Second page"]
    assert result.text == "First page\n\nSecond page"


def test_accepts_exactly_the_page_limit(extractor):
    result = extractor.extract(make_pdf(["One", "Two", "Three"]))

    assert result.page_count == 3


def test_rejects_too_many_pages(extractor):
    with pytest.raises(InvalidFileException) as error:
        extractor.extract(make_pdf(["One", "Two", "Three", "Four"]))

    assert error.value.error_code == "TOO_MANY_PAGES"


def test_rejects_file_that_is_not_a_pdf(extractor):
    with pytest.raises(InvalidFileException) as error:
        extractor.extract(b"hello, I am a text file")

    assert error.value.error_code == "NOT_A_PDF"


def test_rejects_empty_file(extractor):
    with pytest.raises(InvalidFileException) as error:
        extractor.extract(b"")

    assert error.value.error_code == "NOT_A_PDF"


def test_rejects_file_that_is_too_large():
    small_extractor = PdfExtractor(max_bytes=100, max_pages=3)

    with pytest.raises(InvalidFileException) as error:
        small_extractor.extract(make_pdf(["Some text"]))

    assert error.value.error_code == "FILE_TOO_LARGE"


def test_rejects_password_protected_pdf(extractor):
    data = make_pdf(
        ["Secret notes"],
        encryption=pymupdf.PDF_ENCRYPT_AES_256,
        user_pw="userpw",
        owner_pw="ownerpw",
    )

    with pytest.raises(InvalidFileException) as error:
        extractor.extract(data)

    assert error.value.error_code == "ENCRYPTED_PDF"


def test_rejects_corrupted_pdf(extractor):
    with pytest.raises(InvalidFileException) as error:
        extractor.extract(b"%PDF-1.7\nthis is not really a pdf")

    assert error.value.error_code == "CORRUPTED_PDF"


def test_blank_pages_give_empty_text(extractor):
    result = extractor.extract(make_pdf(["", ""]))

    assert result.page_count == 2
    assert result.text.strip() == ""
