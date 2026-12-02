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
ICON_CHARACTERS = re.compile("[-�]")  # icon-font symbols and unknown characters

# Each line's style, for the notes' reading version (DEC-041). Only how a line looks is kept;
# its words are never changed.
# Symbols used as bullets: the usual ones, arrows, geometric shapes ("■", "◆"), and dingbats
# ("❑", "➢", "✓"), which slides exported from presentation programs often use
BULLET_SYMBOLS = "•‣⁃·\u2190-\u21ff\u25a0-\u25ff\u2700-\u27bf"
STARTS_WITH_BULLET = re.compile(
    rf"^[{BULLET_SYMBOLS}]|^[-–*]\s+\S|^(\d{{1,2}}|[a-zA-Z])[.)](\s+\S|$)"
)
ONLY_A_BULLET = re.compile(rf"[{BULLET_SYMBOLS}]")  # a line holding just a bullet symbol
LABEL_MIN_PAGES = 3  # a short line on this many pages is a slide's running title, not a heading
LABEL_MAX_WORDS = 8
MONOSPACE_FONT = re.compile(r"mono|courier|consol|menlo|code|fixed", re.IGNORECASE)
BOLD_FONT = re.compile(r"bold|black|heavy|semibold", re.IGNORECASE)
BOLD_FLAG, MONOSPACE_FLAG = 16, 8  # PyMuPDF's span flags
HEADING_SIZE_RATIO = 1.15  # this much bigger than the body text: a heading
HEADING_MAX_WORDS = 12
BOLD_HEADING_MAX_WORDS = 10
NESTED_BULLET_OFFSET = 10  # points further right than the page's first bullets: a nested bullet


@dataclass
class LineStyle:
    """How one line of the notes looked in the PDF (DEC-041)."""

    kind: str = "text"  # "heading", "label" (a running slide title), "bullet", "code", or "text"
    level: int = 1  # a heading's level (2, 3, or 4) or a bullet's nesting (1 or 2)
    starts_block: bool = True  # the first line of a PDF text block (a new paragraph)


@dataclass
class PdfLine:
    """One line read from a PDF page, with how it looked."""

    x: float
    y: float  # 0.0 at the top of the page, 1.0 at the bottom
    text: str
    size: float = 0.0  # the biggest font size in the line
    bold: bool = False  # every word in the line is bold
    monospace: bool = False  # every word in the line is in a monospace (code) font
    bullet: bool = False  # it starts with a bullet symbol (an icon-font one is removed from text)
    block_start: bool = True  # the first line of its PDF text block


@dataclass
class ExtractionResult:
    """The text pulled out of a PDF."""

    text: str
    pages: list[str]
    page_count: int
    bookmarks: list[tuple[str, int]] = field(default_factory=list)  # (title, page number)
    # How each line looked, by its text without surrounding spaces (DEC-041)
    line_styles: dict[str, LineStyle] = field(default_factory=dict)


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

        return ExtractionResult(
            text=text,
            pages=pages,
            page_count=len(pages),
            bookmarks=bookmarks,
            line_styles=line_styles(cleaned_pages),
        )


def remove_icon_characters(text):
    """Remove icon-font symbols that have no standard meaning."""
    return ICON_CHARACTERS.sub("", text)


def read_page_lines(page):
    """Return a page's lines as PdfLines, in reading order."""
    height = page.rect.height
    lines = []
    for block in page.get_text("dict")["blocks"]:
        first_in_block = True
        bullet_waiting = False  # a line holding only a bullet symbol: the next line is the item
        for line in block.get("lines", []):
            spans = [span for span in line["spans"] if span["text"].strip()]
            raw = "".join(span["text"] for span in line["spans"]).strip()
            text = remove_icon_characters(raw).strip()
            monospace = bool(spans) and all(is_monospace(span) for span in spans)
            if monospace and text:
                # Code written with spaces for its indentation keeps them (DEC-041)
                written = remove_icon_characters("".join(s["text"] for s in line["spans"]))
                text = written.expandtabs(SPACES_PER_LEVEL).rstrip()
            # An icon-font bullet is removed from the text, but the line is still a bullet
            starts_with_icon = bool(raw) and ICON_CHARACTERS.match(raw[0]) is not None
            if not text:
                bullet_waiting = (
                    bullet_waiting or starts_with_icon or bool(ONLY_A_BULLET.fullmatch(raw))
                )
                continue
            x, top = line["bbox"][0], line["bbox"][1]
            lines.append(
                PdfLine(
                    x=x,
                    y=top / height,
                    text=text,
                    size=max((span["size"] for span in spans), default=0.0),
                    bold=bool(spans) and all(is_bold(span) for span in spans),
                    monospace=monospace,
                    bullet=starts_with_icon or bullet_waiting,
                    block_start=first_in_block or bullet_waiting,
                )
            )
            first_in_block = False
            bullet_waiting = False
    return lines


def is_bold(span):
    return bool(span["flags"] & BOLD_FLAG) or bool(BOLD_FONT.search(span.get("font", "")))


def is_monospace(span):
    return bool(span["flags"] & MONOSPACE_FLAG) or bool(
        MONOSPACE_FONT.search(span.get("font", ""))
    )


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
        counts.update({line_key(line.text) for line in lines if in_edge_band(line.y)})

    repeated = {key for key, count in counts.items() if count / len(pages) >= min_share}

    return [
        [line for line in lines if not (in_edge_band(line.y) and line_key(line.text) in repeated)]
        for lines in pages
    ]


def indent_lines(lines):
    """Rebuild code indentation: indent only after a line ending with ':' or '{'."""
    result = []
    levels = []  # (x position, indent level) of the blocks we are currently inside
    previous_text = ""
    for line in lines:
        x, text = line.x, line.text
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


# ---------------------------------------------------------------- line styles (DEC-041)


def body_size(pages):
    """The font size of most of the text (weighted by how much text uses it)."""
    sizes = Counter()
    for lines in pages:
        for line in lines:
            sizes[round(line.size, 1)] += len(line.text)
    return sizes.most_common(1)[0][0] if sizes else 0.0


def heading_levels(pages, body):
    """{font size: heading level} for sizes bigger than the body text: the biggest is level 2,
    the next 3, and any smaller ones 4."""
    sizes = sorted(
        {
            round(line.size, 1)
            for lines in pages
            for line in lines
            if body and line.size >= body * HEADING_SIZE_RATIO
            and len(line.text.split()) <= HEADING_MAX_WORDS
        },
        reverse=True,
    )
    return {size: min(2 + rank, 4) for rank, size in enumerate(sizes)}


def line_styles(pages):
    """{line text: LineStyle} for every line (the first time a text appears decides its style)."""
    body = body_size(pages)
    levels = heading_levels(pages, body)
    labels = running_titles(pages)
    styles = {}
    for lines in pages:
        bullet_xs = [line.x for line in lines if is_bullet(line)]
        first_bullet_x = min(bullet_xs) if bullet_xs else 0.0
        for number, line in enumerate(lines):
            next_starts_block = number + 1 == len(lines) or lines[number + 1].block_start
            alone = line.block_start and next_starts_block
            if line.text.strip() in labels:
                style = LineStyle("label")
            else:
                style = style_of(line, levels, first_bullet_x, alone)
            styles.setdefault(line.text.strip(), style)
    return styles


def running_titles(pages):
    """Short lines repeated on many pages, such as a slide deck's title on every slide. They are
    kept (the words never change) but shown as small labels, not headings."""
    pages_with = Counter()
    for lines in pages:
        pages_with.update({line.text.strip() for line in lines})
    return {
        text
        for text, count in pages_with.items()
        if count >= LABEL_MIN_PAGES
        and len(text.split()) <= LABEL_MAX_WORDS
        and not STARTS_WITH_BULLET.match(text)
    }


def is_bullet(line):
    return line.bullet or STARTS_WITH_BULLET.match(line.text.strip()) is not None


def style_of(line, levels, first_bullet_x, alone):
    """One line's style. levels: {font size: heading level}; alone: the line is a PDF text
    block by itself."""
    words = len(line.text.split())
    if line.monospace:
        return LineStyle("code", starts_block=line.block_start)
    if is_bullet(line):
        nested = line.x > first_bullet_x + NESTED_BULLET_OFFSET
        return LineStyle("bullet", level=2 if nested else 1)
    level = levels.get(round(line.size, 1))
    starts_lowercase = line.text.strip()[:1].islower()  # a wrapped line, not a heading
    if level and words <= HEADING_MAX_WORDS and not starts_lowercase:
        return LineStyle("heading", level=level)
    short_bold = line.bold and alone and words <= BOLD_HEADING_MAX_WORDS
    if short_bold and not starts_lowercase and not line.text.endswith("."):
        return LineStyle("heading", level=4)
    return LineStyle("text", starts_block=line.block_start)
