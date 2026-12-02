"""The reading version of a concept's notes (DEC-041): the same words, arranged for studying.

A concept's content is the exact text cut from the material, and grading, Lino's listening, and
quotes all use it. The reading version only arranges that text into blocks for reading (a study
sheet in the concept pop-up): headings, paragraphs (wrapped lines joined back together), lists,
and code. It is built from how each line looked in the PDF (bybe/importing/pdf_extractor.py's
line styles) and, where the PDF says nothing, from the text itself (guessed_styles). It is kept
only if its words are exactly the content's words (same_words), so it can never add, drop, or
change anything.

A block is one of:
    {"type": "heading", "level": 2 to 4, "text": "..."}
    {"type": "label", "text": "..."}  (a slide's running title, repeated on many pages)
    {"type": "paragraph", "text": "..."}
    {"type": "list", "items": [{"text": "...", "level": 1 or 2}, ...]}
    {"type": "code", "text": "...\\n..."}
"""

import re
from collections import Counter

from bybe.importing.pdf_extractor import (
    BULLET_SYMBOLS,
    LABEL_MAX_WORDS,
    LABEL_MIN_PAGES,
    STARTS_WITH_BULLET,
    LineStyle,
)
from bybe.importing.segmentation import squash

PLAIN_TEXT = LineStyle()
# A bullet symbol, or a dash or star used as one, at the start of a list item
BULLET_MARKER = re.compile(rf"^(?:[{BULLET_SYMBOLS}]\s*|[-–*]\s+)")
# Characters left out when comparing words: bullet symbols and dashes (a list item's bullet is
# shown by the list, and a word broken over two lines keeps its hyphen)
MARKER_CHARACTERS = re.compile(rf"[{BULLET_SYMBOLS}\-–—*]")
BLOCK_TYPES = {"heading", "label", "paragraph", "list", "code"}
MAX_BLOCKS = 2000
# Where one line holds several bullets ("➢Input Devices ➢Output Devices"), each starts an item:
# a bullet symbol (not an arrow or a dot, which also appear inside sentences) after a space
INLINE_BULLET = re.compile("\\s+(?=[\u25a0-\u25ff\u2700-\u27bf•])")
# A list item that is only its marker ("1." or a bullet), whose text is on the next line
ONLY_A_MARKER = re.compile(r"(\d{1,2}|[a-zA-Z])[.)]|")
ENDS_A_SENTENCE = re.compile(r"[.!?:;][\"'”’)]*$")
WRAPPED_LINE_MIN_WORDS = 6  # a line this long without a full stop was wrapped by the PDF
# Guessing from the text alone (no PDF fonts): a short line that starts with a capital, has no
# punctuation, and is in capitals or Title Case reads as a heading ("STUDENT RECORDS")
# A colon only inside ("Before DBMS: Files"); a question mark only at the end ("What Is a DBMS?")
TITLE_LIKE = re.compile(r"[A-Z0-9][^.,;!?]*(?<!:)\??")
TITLE_MAX_WORDS = 6


def reading_blocks(content, styles=None, material=None):
    """The reading version of content; None if its words don't match the content (it is then
    shown as plain text).

    styles: {line text: LineStyle} from the PDF, or None. Where the PDF says nothing more than
    "a new block of text", a guess from the text itself fills in (guessed_styles), so pasted
    text and modules imported before the PDF's styles were kept are readable too.
    material: the whole module's text, to find lines repeated on many slides.
    """
    styles = styles or {}
    guesses = guessed_styles(content, material)
    blocks = []
    for passage in content.split("\n\n"):  # a blank line (a new page or passage) ends any block
        current = None
        for line in passage.split("\n"):
            text = line.strip()
            if not text:
                current = None
                continue
            style = styles.get(text)
            if style is None or (style.kind == "text" and style.starts_block):
                style = guesses.get(text, PLAIN_TEXT)
            if style.kind == "code":
                current = add_line(blocks, current, line.rstrip(), text, style)
                continue
            # Each bullet inside the line starts its own item; the first part keeps the line's style
            first, *more = INLINE_BULLET.split(text)
            current = add_line(blocks, current, first, first, style)
            for part in more:
                level = style.level if style.kind == "bullet" else 1
                current = add_line(blocks, current, part, part, LineStyle("bullet", level=level))
    blocks = without_empty_items(blocks)
    return blocks if blocks and same_words(blocks, content) else None


def add_line(blocks, current, line, text, style):
    """Add one line to the blocks; returns the block it went into (to continue it)."""
    if style.kind == "heading":
        blocks.append({"type": "heading", "level": style.level, "text": text})
        return None
    if style.kind == "label":
        blocks.append({"type": "label", "text": text})
        return None
    if style.kind == "code":
        if current and current["type"] == "code":
            current["text"] += "\n" + line  # code lines stay on their own lines, indentation kept
            return current
        block = {"type": "code", "text": line}
        blocks.append(block)
        return block
    if style.kind == "bullet":
        if not (current and current["type"] == "list"):
            current = {"type": "list", "items": []}
            blocks.append(current)
        current["items"].append({"text": BULLET_MARKER.sub("", text), "level": style.level})
        return current
    # Plain text: a line the PDF wrapped continues the paragraph or list item before it
    if current and current["type"] == "list":
        item = current["items"][-1]
        if ONLY_A_MARKER.fullmatch(item["text"]) or continues(item["text"], text, style):
            item["text"] = join_wrapped(item["text"], text)
            return current
    if current and current["type"] == "paragraph" and continues(current["text"], text, style):
        current["text"] = join_wrapped(current["text"], text)
        return current
    block = {"type": "paragraph", "text": text}
    blocks.append(block)
    return block


def without_empty_items(blocks):
    """Drop list items left empty: a line that was only an arrow or a bullet, as in a diagram
    slide (symbols are not words, so no words are lost)."""
    kept = []
    for block in blocks:
        if block["type"] == "list":
            block["items"] = [item for item in block["items"] if item["text"].strip()]
            if not block["items"]:
                continue
        kept.append(block)
    return kept


def guessed_styles(content, material=None):
    """{line text: LineStyle} guessed from the text alone: bullets by their symbol or number,
    a slide's running title by how often it repeats, and a heading by looking like a title.
    A line that carries on an unfinished sentence above it is never a heading."""
    repeats = Counter(line.strip() for line in (material or content).split("\n") if line.strip())
    styles = {}
    before = ""
    for line in content.split("\n"):
        text = line.strip()
        if not text:
            before = ""
            continue
        if text not in styles:
            unfinished = len(before.split()) >= WRAPPED_LINE_MIN_WORDS and not ENDS_A_SENTENCE.search(
                before
            )
            styles[text] = guess_style(text, repeats[text], unfinished)
        before = text
    return styles


def guess_style(text, times, unfinished):
    words = text.split()
    if STARTS_WITH_BULLET.match(text):
        return LineStyle("bullet")
    if times >= LABEL_MIN_PAGES and len(words) <= LABEL_MAX_WORDS:
        return LineStyle("label")
    if not unfinished and len(text) >= 3 and looks_like_a_title(text, words):
        return LineStyle("heading", level=4)
    return PLAIN_TEXT


def looks_like_a_title(text, words):
    """A short line with no punctuation, in capitals or with most words capitalised."""
    if len(words) > TITLE_MAX_WORDS or not TITLE_LIKE.fullmatch(text):
        return False
    lettered = [word for word in words if word[:1].isalpha()]
    small = {
        "a", "an", "and", "as", "at", "by", "for", "from", "in", "into", "is", "of", "on", "or",
        "the", "to", "vs", "with",
    }
    capitalised = [word for word in lettered if word[0].isupper() or word.lower() in small]
    return bool(lettered) and len(capitalised) == len(lettered)


def continues(before, text, style):
    """Does this line carry on the text before it? Yes if the PDF kept them in one block, if it
    starts in lowercase, or if the text before is long and has no full stop (some PDFs put
    every line in a block of its own)."""
    if not style.starts_block or text[:1].islower() or before.endswith((",", "(")):
        return True
    return len(before.split()) >= WRAPPED_LINE_MIN_WORDS and not ENDS_A_SENTENCE.search(before)


def join_wrapped(before, after):
    """Join two lines the PDF wrapped: a word broken with a hyphen is joined without a space."""
    if not before:
        return after
    if re.search(r"[A-Za-z]-$", before):
        return before + after
    return f"{before} {after}"


def words_of(text):
    """The text with spaces, case, look-alike characters, and bullet symbols set aside."""
    return MARKER_CHARACTERS.sub("", squash(text))


def blocks_text(blocks):
    parts = []
    for block in blocks:
        if block["type"] == "list":
            parts.extend(item["text"] for item in block["items"])
        else:
            parts.append(block["text"])
    return "\n".join(parts)


def same_words(blocks, content):
    """Do the blocks hold exactly the content's words, in the same order?"""
    return words_of(blocks_text(blocks)) == words_of(content)


def clean_reading(raw, content):
    """A reading version sent back by the browser when a module is saved, checked: the right
    shape and exactly the content's words. Returns the blocks, or None to show plain text."""
    if not isinstance(raw, list) or not raw or len(raw) > MAX_BLOCKS:
        return None
    blocks = []
    for item in raw:
        block = clean_block(item)
        if block is None:
            return None
        blocks.append(block)
    return blocks if same_words(blocks, content) else None


def clean_block(item):
    """One block with only the expected fields, or None if it isn't a valid block."""
    if not isinstance(item, dict) or item.get("type") not in BLOCK_TYPES:
        return None
    kind = item["type"]
    if kind == "list":
        items = item.get("items")
        if not isinstance(items, list) or not items:
            return None
        cleaned = []
        for entry in items:
            if not isinstance(entry, dict) or not isinstance(entry.get("text"), str):
                return None
            level = entry.get("level", 1)
            cleaned.append({"text": entry["text"], "level": 2 if level == 2 else 1})
        return {"type": "list", "items": cleaned}
    if not isinstance(item.get("text"), str):
        return None
    if kind == "heading":
        level = item.get("level")
        return {"type": "heading", "level": level if level in (2, 3, 4) else 3, "text": item["text"]}
    return {"type": kind, "text": item["text"]}
