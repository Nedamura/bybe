"""The reading version of a concept's notes (DEC-041): the same words, arranged for studying.

A concept's content is the exact text cut from the material, and grading, Lino's listening, and
quotes all use it. The reading version only arranges that text into blocks for the Notes reader:
headings, paragraphs (lines wrapped by the PDF joined back together), lists, and code. It is
built from how each line looked in the PDF (bybe/importing/pdf_extractor.py's line styles), and
kept only if its words are exactly the content's words (same_words), so it can never add,
drop, or change anything.

A block is one of:
    {"type": "heading", "level": 2 to 4, "text": "..."}
    {"type": "paragraph", "text": "..."}
    {"type": "list", "items": [{"text": "...", "level": 1 or 2}, ...]}
    {"type": "code", "text": "...\\n..."}
"""

import re

from bybe.importing.pdf_extractor import BULLET_SYMBOLS, LineStyle
from bybe.importing.segmentation import squash

PLAIN_TEXT = LineStyle()
# A bullet symbol, or a dash or star used as one, at the start of a list item
BULLET_MARKER = re.compile(rf"^(?:[{BULLET_SYMBOLS}]\s*|[-–*]\s+)")
# Characters left out when comparing words: bullet symbols and dashes (a list item's bullet is
# shown by the list, and a word broken over two lines keeps its hyphen)
MARKER_CHARACTERS = re.compile(rf"[{BULLET_SYMBOLS}\-–—*]")
BLOCK_TYPES = {"heading", "paragraph", "list", "code"}
MAX_BLOCKS = 2000


def reading_blocks(content, styles):
    """The reading version of content, from {line text: LineStyle}; None if its words don't
    match the content (it is then shown as plain text)."""
    blocks = []
    for passage in content.split("\n\n"):  # a blank line (a new page or passage) ends any block
        current = None
        for line in passage.split("\n"):
            text = line.strip()
            if not text:
                current = None
                continue
            style = styles.get(text, PLAIN_TEXT)
            current = add_line(blocks, current, line.rstrip(), text, style)
    return blocks if blocks and same_words(blocks, content) else None


def add_line(blocks, current, line, text, style):
    """Add one line to the blocks; returns the block it went into (to continue it)."""
    if style.kind == "heading":
        blocks.append({"type": "heading", "level": style.level, "text": text})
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
    if current and not style.starts_block:
        if current["type"] == "list":
            item = current["items"][-1]
            item["text"] = join_wrapped(item["text"], text)
            return current
        if current["type"] == "paragraph":
            current["text"] = join_wrapped(current["text"], text)
            return current
    block = {"type": "paragraph", "text": text}
    blocks.append(block)
    return block


def join_wrapped(before, after):
    """Join two lines the PDF wrapped: a word broken with a hyphen is joined without a space."""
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
