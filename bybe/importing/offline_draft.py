"""Split material into rough concepts without AI, for when Gemini is unavailable (DEC-021).

Pages (or, for pasted text, paragraphs) are grouped into chunks of about 200 words. Chunks break
and take their titles at the PDF's meaningful bookmarks. The text is cut exactly, as with Gemini.
"""

import logging
import re

from bybe.ai.exceptions import AIServiceUnavailable
from bybe.importing.domain_classifier import find_cs_it_terms
from bybe.importing.segmentation import (
    DraftConcept,
    Segmentation,
    cut_sections,
    join_pages,
    merge_down_to,
    number_lines,
    terms_found_in,
)

SLIDE_PREFIX = re.compile(r"^slide\s*\d+\s*[:.-]?\s*", re.IGNORECASE)  # "Slide 3:", "slide 12 -"
BOOKMARK_MAX_WORDS = 10
HEADING_MAX_WORDS = 8
LINES_TO_SEARCH_FOR_A_HEADING = 3
KEY_TERMS_PER_CONCEPT = 6
REAL_WORD = re.compile(r"[^\W\d_]{3}")  # three letters in a row

logger = logging.getLogger(__name__)


def clean_bookmark_title(title):
    """Tidy a bookmark name, or return "" if it is not a useful topic name."""
    title = SLIDE_PREFIX.sub("", " ".join(title.split()))
    if len(title.split()) > BOOKMARK_MAX_WORDS:
        return ""
    return title


def meaningful_bookmarks(bookmarks, page_count):
    """Return {page: title} for bookmarks with useful names, skipping repeats of the one before."""
    kept = {}
    previous_title = ""
    for title, page in bookmarks:
        title = clean_bookmark_title(title)
        if not title or not 1 <= page <= page_count or page in kept:
            continue
        if title.casefold() != previous_title.casefold():
            kept[page] = title
        previous_title = title
    return kept


def is_heading(text):
    """A short line starting with a capital letter or a digit, with at least one real word."""
    text = " ".join(text.split())
    return (
        1 <= len(text.split()) <= HEADING_MAX_WORDS
        and (text[0].isupper() or text[0].isdigit())
        and bool(REAL_WORD.search(text))
    )


def unit_starts(lines, page_count):
    """Line indexes where each page begins, or where each paragraph begins for one-page material."""
    starts = [0]
    for index in range(1, len(lines)):
        line, previous = lines[index], lines[index - 1]
        if page_count > 1:
            new_unit = line.page != previous.page
        else:
            new_unit = line.start > previous.start + len(previous.text) + 1  # a blank line between
        if new_unit:
            starts.append(index)
    return starts


def count_line_words(lines):
    return sum(len(line.text.split()) for line in lines)


def group_starts(lines, starts, bookmark_pages, target_words):
    """Choose where chunks begin: when the chunk is full, or at a bookmark once it is half full."""
    groups = []
    words_in_group = 0
    for number, start in enumerate(starts):
        end = starts[number + 1] if number + 1 < len(starts) else len(lines)
        at_bookmark = lines[start].page in bookmark_pages
        if (
            not groups
            or words_in_group >= target_words
            or (at_bookmark and words_in_group >= target_words // 2)
        ):
            groups.append(start)
            words_in_group = 0
        words_in_group += count_line_words(lines[start:end])
    if len(groups) > 1 and words_in_group < target_words // 2:
        groups.pop()  # a very small last chunk joins the one before it
    return groups


def first_heading(lines):
    """The first heading-like line, tidied, or "" if there is none."""
    for line in lines:
        if is_heading(line.text):
            return " ".join(line.text.split())
    return ""


def chunk_title(chunk, bookmarks):
    """The bookmark on the chunk's first page, else a heading near its start, else its pages."""
    if chunk[0].page in bookmarks:
        return bookmarks[chunk[0].page]
    heading = first_heading(chunk[:LINES_TO_SEARCH_FOR_A_HEADING])
    if heading:
        return heading
    first, last = chunk[0].page, chunk[-1].page
    return f"Pages {first}-{last}" if last > first else f"Page {first}"


def dictionary_terms(content):
    """The most frequent CS/IT dictionary terms that appear in the content."""
    common = [term for term, _ in find_cs_it_terms(content).most_common(KEY_TERMS_PER_CONCEPT)]
    return terms_found_in(common, content)


def offline_draft(pages, bookmarks, max_concepts, target_words):
    """Split pages into rough concepts of exact text, without AI. bookmarks are (title, page)."""
    lines = number_lines(pages)
    if not lines:
        return Segmentation(concepts=[], skipped=[], rejected_marks=0, offline_mode=True)

    page_count = len(pages)
    marks = meaningful_bookmarks(bookmarks, page_count) if page_count > 1 else {}
    groups = group_starts(lines, unit_starts(lines, page_count), set(marks), target_words)

    placed = []
    for number, start in enumerate(groups):
        end = groups[number + 1] if number + 1 < len(groups) else len(lines)
        placed.append((start, chunk_title(lines[start:end], marks)))

    concepts = [
        DraftConcept(
            title=section.title,
            content=section.content,
            key_terms=dictionary_terms(section.content),
            pages=section.pages,
            passages=[(section.start, section.content)],
        )
        for section in cut_sections(lines, join_pages(pages), placed)
    ]
    return Segmentation(
        concepts=merge_down_to(concepts, max_concepts),
        skipped=[],
        rejected_marks=0,
        suggested_title=first_heading(lines),
        offline_mode=True,
    )


class FallbackSegmenter:
    """Splits with Gemini when it can, and with the offline draft when Gemini is unavailable."""

    def __init__(self, gemini_segmenter, max_concepts, offline_words):
        self.gemini_segmenter = gemini_segmenter
        self.max_concepts = max_concepts
        self.offline_words = offline_words

    def split(self, pages, bookmarks):
        """Return a Segmentation; its offline_mode is True when the offline draft was used."""
        try:
            return self.gemini_segmenter.split(pages)
        except AIServiceUnavailable:
            logger.info("Gemini could not split the material, so the offline draft is used.")
            return offline_draft(pages, bookmarks, self.max_concepts, self.offline_words)
