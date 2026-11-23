import pymupdf
import pytest

from bybe.importing.exceptions import InvalidFileException, UnreadableDocumentException
from bybe.importing.pdf_extractor import PdfExtractor, remove_icon_characters


def make_pdf(page_texts, bookmarks=None, **save_options):
    """Build a PDF in memory, one page per text, and return its bytes.

    bookmarks is an optional list of (title, page number) pairs.
    """
    document = pymupdf.open()
    for text in page_texts:
        page = document.new_page()
        page.insert_text((72, 72), text)
    if bookmarks:
        document.set_toc([[1, title, page] for title, page in bookmarks])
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


def make_slides(pages, header=None, footer=None):
    """Build a PDF from lines of (indent level, text), with an optional header and footer."""
    document = pymupdf.open()
    for number, lines in enumerate(pages, start=1):
        page = document.new_page()
        if header:
            page.insert_text((72, 40), header)
        for row, (level, text) in enumerate(lines):
            page.insert_text((72 + level * 20, 150 + row * 20), text)
        if footer:
            page.insert_text((72, 810), footer.format(number=number))
    data = document.tobytes()
    document.close()
    return data


def test_removes_repeated_headers_and_page_numbers(extractor):
    data = make_slides(
        [
            [(0, "1"), (0, "Arrays store items")],
            [(0, "1"), (0, "Loops repeat steps")],
            [(0, "1"), (0, "Functions group code")],
        ],
        header="Course Title",
        footer="Page {number}",
    )

    result = extractor.extract(data)

    assert result.pages == [
        "1\nArrays store items",
        "1\nLoops repeat steps",
        "1\nFunctions group code",
    ]


def test_keeps_repeated_lines_in_short_documents(extractor):
    data = make_slides([[(0, "Arrays")], [(0, "Loops")]], header="Course Title")

    result = extractor.extract(data)

    assert result.pages == ["Course Title\nArrays", "Course Title\nLoops"]


def test_keeps_code_indentation(extractor):
    data = make_slides([[(0, "class Dog:"), (1, "def speak(self):"), (2, 'return "Woof"')]])

    result = extractor.extract(data)

    assert result.text == 'class Dog:\n    def speak(self):\n        return "Woof"'


def test_does_not_indent_ordinary_text(extractor):
    data = make_slides([[(0, "Databases"), (3, "A centered subtitle"), (0, "Body text")]])

    result = extractor.extract(data)

    assert result.text == "Databases\nA centered subtitle\nBody text"


def test_remove_icon_characters():
    assert remove_icon_characters("\uf075Relational Model\ufffd") == "Relational Model"


def test_rejects_pdf_whose_pages_are_only_images(extractor):
    image = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 20, 20), False)
    image.clear_with(200)
    document = pymupdf.open()
    page = document.new_page()
    page.insert_image(pymupdf.Rect(72, 72, 300, 300), pixmap=image)
    data = document.tobytes()
    document.close()

    with pytest.raises(UnreadableDocumentException) as error:
        extractor.extract(data)

    assert error.value.error_code == "IMAGE_ONLY_PDF"


def test_returns_the_pdfs_bookmarks(extractor):
    data = make_pdf(["Cover", "Keys", "Joins"], bookmarks=[("Keys", 2), ("Joins", 3)])

    result = extractor.extract(data)

    assert result.bookmarks == [("Keys", 2), ("Joins", 3)]


def test_a_pdf_without_bookmarks_has_none(extractor):
    assert extractor.extract(make_pdf(["Only page"])).bookmarks == []
