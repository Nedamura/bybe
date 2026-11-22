from dataclasses import dataclass

import pymupdf

from bybe.importing.exceptions import InvalidFileException

PDF_SIGNATURE = b"%PDF-"


@dataclass
class ExtractionResult:
    """The text pulled out of a PDF."""

    text: str
    pages: list[str]
    page_count: int


class PdfExtractor:
    """Checks a PDF and extracts its text, page by page."""

    def __init__(self, max_bytes, max_pages):
        self.max_bytes = max_bytes
        self.max_pages = max_pages

    def extract(self, data):
        """Return an ExtractionResult, or raise InvalidFileException."""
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
            raise InvalidFileException(
                "CORRUPTED_PDF", "This PDF is damaged and can't be opened."
            )

        with document:
            if document.needs_pass:
                raise InvalidFileException(
                    "ENCRYPTED_PDF", "This PDF is password-protected."
                )

            if document.page_count > self.max_pages:
                raise InvalidFileException(
                    "TOO_MANY_PAGES",
                    f"This PDF has {document.page_count} pages. The limit is {self.max_pages}.",
                )

            pages = [page.get_text().strip() for page in document]

        return ExtractionResult(
            text="\n\n".join(pages),
            pages=pages,
            page_count=len(pages),
        )
