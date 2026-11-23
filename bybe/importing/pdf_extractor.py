import re
from collections import Counter
from dataclasses import dataclass, field

import pymupdf

from bybe.importing.exceptions import InvalidFileException, UnreadableDocumentException

PDF_SIGNATURE = b"%PDF-"

# Cleaning up extracted lines (DEC-022)
EDGE_BAND = 0.15  # headers and footers live in the top and bottom 15% of a page
BLOCK_OPENERS = (":", "{")  # code lines that start an indented block end with these
INDENT_TOLERANCE = 3  # points; smaller sideways differences count as the same position
SPACES_PER_LEVEL = 4
ICON_CHARACTERS = re.compile("[\ue000-\uf8ff\ufffd]")  # icon-font symbols and unknown characters


@dataclass
class ExtractionResult:
    """The text pulled out of a PDF."""

    text: str
    pages: list[str]
    page_count: int
    bookmarks: list[tuple[str, int]] = field(default_factory=list)  # (title, page number)


class PdfExtractor:
    """Checks a PDF and extracts its text, page by page."""

    def __init__(self, max_bytes, max_pages, repeated_line_share=0.5):
        self.max_bytes = max_bytes
        self.max_pages = max_pages
        self.repeated_line_share = repeated_line_share

    def extract(self, data):
        """Return an ExtractionResult, or raise a StudyMaterialError."""
        if len(data) > self.max_bytes:
            raise InvalidFileException(
                "FILE_TOO_LARGE",
                f"This file is too large. The limit is {self.max_bytes // (1024 * 1024)} MB.",
            )

        if not data.startswith(PDF_SIGNATURE):
            raise InvalidFileException("NOT_A_PDF", "This file isn't a PDF.")

        try:
            document = pymupdf.open(stream=data, filetype="pdf")
        except pymupdf.FileDataError:
            raise InvalidFileException("CORRUPTED_PDF", "This PDF is damaged and can't be opened.")

        with document:
            if document.needs_pass:
                raise InvalidFileException("ENCRYPTED_PDF", "This PDF is password-protected.")

            if document.page_count > self.max_pages:
                raise InvalidFileException(
                    "TOO_MANY_PAGES",
                    f"This PDF has {document.page_count} pages. The limit is {self.max_pages}.",
                )

            raw_pages = [read_page_lines(page) for page in document]
            has_images = any(page.get_images() for page in document)
            bookmarks = [(title, page) for _, title, page in document.get_toc()]

        cleaned_pages = remove_repeated_lines(raw_pages, self.repeated_line_share)
        pages = ["\n".join(indent_lines(lines)) for lines in cleaned_pages]
        text = "\n\n".join(pages)

        if not text.strip() and has_images:
            raise UnreadableDocumentException(
                "IMAGE_ONLY_PDF",
                "This PDF's pages are images, so its text can't be read. "
                "Try a text-based PDF, or copy and paste the text instead.",
            )

        return ExtractionResult(text=text, pages=pages, page_count=len(pages), bookmarks=bookmarks)


def remove_icon_characters(text):
    """Remove icon-font symbols that have no standard meaning."""
    return ICON_CHARACTERS.sub("", text)


def read_page_lines(page):
    """Return a page's lines as (x, y, text). y is 0.0 at the top and 1.0 at the bottom."""
    height = page.rect.height
    lines = []
    for block in page.get_text("dict")["blocks"]:
        for line in block.get("lines", []):
            text = "".join(span["text"] for span in line["spans"])
            text = remove_icon_characters(text).strip()
            if text:
                x, top = line["bbox"][0], line["bbox"][1]
                lines.append((x, top / height, text))
    return lines


def line_key(text):
    """Make lines that differ only by numbers match, e.g. 'Page 3' and 'Page 12'."""
    return re.sub(r"\d+", "#", text.lower())


def in_edge_band(y):
    """Is this position near the top or bottom of the page?"""
    return y < EDGE_BAND or y > 1 - EDGE_BAND


def remove_repeated_lines(pages, min_share):
    """Drop header/footer lines: near the top or bottom, and repeated on many pages."""
    if len(pages) < 3:
        return pages

    counts = Counter()
    for lines in pages:
        counts.update({line_key(text) for _, y, text in lines if in_edge_band(y)})

    repeated = {key for key, count in counts.items() if count / len(pages) >= min_share}

    return [
        [
            (x, y, text)
            for x, y, text in lines
            if not (in_edge_band(y) and line_key(text) in repeated)
        ]
        for lines in pages
    ]


def indent_lines(lines):
    """Rebuild code indentation: indent only after a line ending with ':' or '{'."""
    result = []
    levels = []  # (x position, indent level) of the blocks we are currently inside
    previous_text = ""
    for x, _, text in lines:
        opens_block = previous_text.endswith(BLOCK_OPENERS)
        if levels and opens_block and x > levels[-1][0] + INDENT_TOLERANCE:
            levels.append((x, levels[-1][1] + 1))
        else:
            while levels and x < levels[-1][0] - INDENT_TOLERANCE:
                levels.pop()
            if not levels or abs(x - levels[-1][0]) > INDENT_TOLERANCE:
                levels = [(x, 0)]
        result.append(" " * (levels[-1][1] * SPACES_PER_LEVEL) + text)
        previous_text = text
    return result
