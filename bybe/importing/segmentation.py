"""Cut study material into concepts at the lines Gemini points to (DEC-021, amended 2026-11-23).

Gemini never writes concept text. It only says "a section starts at line 12" and gives the
section a title. This module checks those line numbers and cuts the exact source text.
"""

import unicodedata
from dataclasses import dataclass, field

from bybe.importing.text_validator import count_words

NEARBY_OFFSETS = (0, 1, -1, 2, -2, 3, -3)  # a line number may be off by up to 3 lines
LINES_TO_COMPARE = 3  # first_words may run on into the next lines
CHARACTERS_TO_COMPARE = 40  # enough of first_words to recognise a line
SKIP_LABEL = "skip"
TITLE_MAX_LENGTH = 200

# Curly quotes and long dashes count as their plain keyboard versions.
LOOK_ALIKE_CHARACTERS = str.maketrans(
    {
        "\u2018": "'",
        "\u2019": "'",  # curly single quotes
        "\u201c": '"',
        "\u201d": '"',  # curly double quotes
        "\u2013": "-",
        "\u2014": "-",  # en dash and em dash
    }
)


@dataclass
class NumberedLine:
    """One non-empty line of the material, and where it sits."""

    number: int
    start: int  # position of the line's first character in the full text
    page: int
    text: str


@dataclass
class SectionMark:
    """Gemini's answer for one section: where it starts and which concept it belongs to."""

    start_line: int
    first_words: str
    title: str  # a concept title, or "skip"


@dataclass
class DraftConcept:
    """A concept ready for the preview. Its content is exact text from the material."""

    title: str
    content: str
    key_terms: list[str] = field(default_factory=list)
    pages: list[int] = field(default_factory=list)
    # (start position, text) of each passage. Used only in memory, to keep passages in source order.
    passages: list[tuple[int, str]] = field(default_factory=list)


@dataclass
class Section:
    """One piece of the material between two marks, before pieces are grouped into concepts."""

    title: str
    start: int  # where the piece starts in the full text
    content: str
    pages: list[int]


@dataclass
class SkippedPart:
    """Material that belongs to no concept, such as a cover page or a list of references."""

    content: str
    pages: list[int]


@dataclass
class Segmentation:
    """The result of cutting material into concepts."""

    concepts: list[DraftConcept]
    skipped: list[SkippedPart]
    rejected_marks: int  # marks that could not be placed; their text joins the previous section
    suggested_title: str = ""  # a short title for the whole module, when one is known
    offline_mode: bool = False  # True when made without Gemini (the offline draft)


def join_pages(pages):
    """Join pages the same way the PDF extractor does."""
    return "\n\n".join(pages)


def number_lines(pages):
    """Number every non-empty line, remembering where it starts in join_pages(pages)."""
    lines = []
    position = 0
    for page_number, page in enumerate(pages, start=1):
        for line_text in page.split("\n"):
            if line_text.strip():
                lines.append(NumberedLine(len(lines) + 1, position, page_number, line_text))
            position += len(line_text) + 1  # + 1 for the "\n" after the line
        position += 1  # pages are separated by "\n\n": one more "\n"
    return lines


def squash(text):
    """Lowercase text with look-alike characters unified and all whitespace removed, for comparing."""
    text = unicodedata.normalize("NFKC", text).translate(LOOK_ALIKE_CHARACTERS).lower()
    return "".join(text.split())


def starts_with_words(lines, index, first_words):
    """Does the text from lines[index] onward start with first_words?"""
    wanted = squash(first_words)[:CHARACTERS_TO_COMPARE]
    nearby = " ".join(line.text for line in lines[index : index + LINES_TO_COMPARE])
    return bool(wanted) and squash(nearby).startswith(wanted)


def find_line(lines, mark):
    """Return the index of the line the mark points to, or None if no nearby line matches first_words."""
    index = mark.start_line - 1  # line 1 is lines[0]
    for offset in NEARBY_OFFSETS:
        candidate = index + offset
        if 0 <= candidate < len(lines) and starts_with_words(lines, candidate, mark.first_words):
            return candidate
    return None


def place_marks(lines, marks):
    """Return (placed, rejected): placed is a list of (line index, title), in order."""
    placed = []
    rejected = 0
    for mark in marks:
        index = find_line(lines, mark)
        if index is None or not mark.title.strip():
            rejected += 1
            continue
        if placed and index <= placed[-1][0]:  # sections must move forward through the text
            rejected += 1
            continue
        placed.append((index, mark.title.strip()[:TITLE_MAX_LENGTH]))
    return placed, rejected


def cut_sections(lines, text, placed):
    """Cut the text at each placed line into a Section."""
    sections = []
    for number, (index, title) in enumerate(placed):
        is_last = number + 1 == len(placed)
        end_index = len(lines) if is_last else placed[number + 1][0]
        start = lines[index].start
        end = len(text) if is_last else lines[end_index].start
        pages = sorted({line.page for line in lines[index:end_index]})
        sections.append(Section(title, start, text[start:end].strip(), pages))
    return sections


def join_passages(passages):
    """Join (start, text) passages in source order, separated by a blank line (DEC-021)."""
    return "\n\n".join(text for _, text in sorted(passages))


def group_concepts(sections, key_terms):
    """Group sections by title (a revisited topic joins its earlier sections), keeping first-seen order."""
    terms_by_title = {title.strip().casefold(): terms for title, terms in key_terms.items()}
    concepts = {}
    for section in sections:
        group = section.title.casefold()
        if group not in concepts:
            concepts[group] = DraftConcept(title=section.title, content="")
        concept = concepts[group]
        concept.passages.append((section.start, section.content))
        concept.pages = sorted(set(concept.pages) | set(section.pages))

    for group, concept in concepts.items():
        concept.content = join_passages(concept.passages)
        concept.key_terms = terms_found_in(terms_by_title.get(group, []), concept.content)
    return list(concepts.values())


def terms_found_in(terms, content):
    """Keep the terms that really appear in the content, without duplicates."""
    squashed_content = squash(content)
    kept = []
    for term in terms:
        term = term.strip()
        if squash(term) and squash(term) in squashed_content and term not in kept:
            kept.append(term)
    return kept


def merge_down_to(concepts, max_concepts):
    """Merge the smallest concept into its smaller neighbour until at most max_concepts remain."""
    concepts = list(concepts)
    while len(concepts) > max_concepts:
        sizes = [count_words(concept.content) for concept in concepts]
        smallest = sizes.index(min(sizes))
        if smallest == 0:
            neighbour = 1
        elif smallest == len(concepts) - 1:
            neighbour = smallest - 1
        elif sizes[smallest - 1] <= sizes[smallest + 1]:
            neighbour = smallest - 1
        else:
            neighbour = smallest + 1

        first, second = sorted((smallest, neighbour))
        concepts[first : second + 1] = [
            combine(concepts[first], concepts[second], title=concepts[neighbour].title)
        ]
    return concepts


def combine(first, second, title):
    """Join two neighbouring concepts into one, with all their passages in source order."""
    passages = sorted(first.passages + second.passages)
    return DraftConcept(
        title=title,
        content=join_passages(passages),
        key_terms=first.key_terms
        + [term for term in second.key_terms if term not in first.key_terms],
        pages=sorted(set(first.pages) | set(second.pages)),
        passages=passages,
    )


def segment(pages, marks, key_terms, max_concepts):
    """Cut the pages into concepts at Gemini's marks. key_terms maps a concept title to its terms."""
    lines = number_lines(pages)
    if not lines:
        return Segmentation(concepts=[], skipped=[], rejected_marks=len(marks))

    placed, rejected = place_marks(lines, marks)
    if not placed or placed[0][0] > 0:
        placed.insert(0, (0, SKIP_LABEL))  # text before the first section belongs to no concept

    sections = cut_sections(lines, join_pages(pages), placed)
    skipped = [
        SkippedPart(section.content, section.pages)
        for section in sections
        if section.title.casefold() == SKIP_LABEL
    ]
    concept_sections = [section for section in sections if section.title.casefold() != SKIP_LABEL]
    concepts = merge_down_to(group_concepts(concept_sections, key_terms), max_concepts)
    return Segmentation(concepts=concepts, skipped=skipped, rejected_marks=rejected)
