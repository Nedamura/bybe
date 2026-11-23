from bybe.importing.segmentation import (
    DraftConcept,
    SectionMark,
    join_pages,
    merge_down_to,
    number_lines,
    segment,
    terms_found_in,
)

PAGES = [
    "Introduction to Databases\nWeek 4",  # page 1: a cover (lines 1-2)
    "A primary key identifies each row.\nNo two rows share a primary key.",  # page 2: lines 3-4
    "A foreign key points to a primary key\nin another table.",  # page 3: lines 5-6
    "Back to primary keys:\na primary key can never be empty.",  # page 4: lines 7-8
    "References\nElmasri and Navathe.",  # page 5: lines 9-10
]


def mark(line, first_words, title):
    return SectionMark(start_line=line, first_words=first_words, title=title)


MARKS = [
    mark(3, "A primary key identifies", "Primary keys"),
    mark(5, "A foreign key points", "Foreign keys"),
    mark(7, "Back to primary keys", "Primary keys"),
    mark(9, "References", "skip"),
]


def test_lines_are_numbered_with_their_page_and_position():
    pages = ["First line\n\nSecond line", "Third line"]

    lines = number_lines(pages)

    assert [(line.number, line.page, line.text) for line in lines] == [
        (1, 1, "First line"),
        (2, 1, "Second line"),
        (3, 2, "Third line"),
    ]
    text = join_pages(pages)
    assert all(text[line.start : line.start + len(line.text)] == line.text for line in lines)


def test_concepts_are_exact_text_cut_at_the_marked_lines():
    result = segment(PAGES, MARKS[:2], key_terms={}, max_concepts=30)

    first, second = result.concepts
    assert first.title == "Primary keys"
    assert first.content == "A primary key identifies each row.\nNo two rows share a primary key."
    assert first.pages == [2]
    assert second.title == "Foreign keys"
    assert second.content.startswith("A foreign key points to a primary key\nin another table.")
    assert all(concept.content in join_pages(PAGES) for concept in result.concepts)
    assert result.offline_mode is False


def test_a_revisited_topic_is_grouped_with_its_earlier_section():
    result = segment(PAGES, MARKS, key_terms={}, max_concepts=30)

    assert [concept.title for concept in result.concepts] == [
        "Primary keys",
        "Foreign keys",
    ]
    primary_keys = result.concepts[0]
    assert primary_keys.content.endswith("a primary key can never be empty.")
    assert "foreign key points" not in primary_keys.content
    assert primary_keys.pages == [2, 4]


def test_skipped_sections_and_text_before_the_first_section_are_set_aside():
    result = segment(PAGES, MARKS, key_terms={}, max_concepts=30)

    assert [part.content for part in result.skipped] == [
        "Introduction to Databases\nWeek 4",
        "References\nElmasri and Navathe.",
    ]
    assert [part.pages for part in result.skipped] == [[1], [5]]


def test_a_line_number_that_is_slightly_off_is_corrected_by_first_words():
    marks = [mark(5, "A primary key identifies", "Primary keys")]  # really line 3

    result = segment(PAGES, marks, key_terms={}, max_concepts=30)

    assert result.rejected_marks == 0
    assert result.concepts[0].content.startswith("A primary key identifies each row.")


def test_first_words_ignore_case_spacing_quotes_and_line_breaks():
    pages = [
        "Cover",
        "It\u2019s a  \u201cforeign\u201d\nkey example",
    ]  # curly quotes, double space
    marks = [mark(2, 'it\'s a "FOREIGN" key', "Foreign keys")]

    result = segment(pages, marks, key_terms={}, max_concepts=30)

    assert result.rejected_marks == 0
    assert result.concepts[0].title == "Foreign keys"


def test_a_mark_whose_words_are_not_there_is_rejected_and_its_text_stays_with_the_previous_section():
    marks = [MARKS[0], mark(5, "Invented words that are nowhere", "Foreign keys")]

    result = segment(PAGES, marks, key_terms={}, max_concepts=30)

    assert result.rejected_marks == 1
    assert [concept.title for concept in result.concepts] == ["Primary keys"]
    assert "A foreign key points" in result.concepts[0].content


def test_a_mark_that_goes_backwards_is_rejected():
    marks = [MARKS[1], mark(3, "A primary key identifies", "Primary keys")]

    result = segment(PAGES, marks, key_terms={}, max_concepts=30)

    assert result.rejected_marks == 1
    assert [concept.title for concept in result.concepts] == ["Foreign keys"]


def test_with_no_usable_marks_everything_is_skipped():
    result = segment(PAGES, [mark(99, "Nothing", "Lost")], key_terms={}, max_concepts=30)

    assert result.concepts == []
    assert result.skipped[0].content == join_pages(PAGES)


def test_only_key_terms_found_in_the_concept_are_kept():
    key_terms = {"primary keys": ["Primary Key", "row", "row", "foreign key", "B-tree"]}

    result = segment(PAGES, MARKS[:2], key_terms=key_terms, max_concepts=30)

    assert result.concepts[0].key_terms == ["Primary Key", "row"]


def test_terms_found_in_ignores_case_and_spacing():
    assert terms_found_in(["primarykey", "Primary  Key", ""], "A primary key.") == [
        "primarykey",
        "Primary  Key",
    ]


def concept(title, words, start):
    """A test concept of `words` words, with one passage starting at position `start`."""
    content = " ".join([title.lower()] * words)
    return DraftConcept(
        title=title,
        content=content,
        key_terms=[title],
        pages=[words],
        passages=[(start, content)],
    )


def test_too_many_concepts_are_merged_smallest_into_its_smaller_neighbour():
    concepts = [
        concept("A", 50, 0),
        concept("B", 10, 100),
        concept("C", 30, 200),
        concept("D", 40, 300),
    ]

    merged = merge_down_to(concepts, max_concepts=3)

    assert [c.title for c in merged] == ["A", "C", "D"]
    assert merged[1].content == "b " * 9 + "b\n\n" + "c " * 29 + "c"
    assert merged[1].key_terms == ["B", "C"]
    assert merged[1].pages == [10, 30]


def test_merging_continues_until_the_limit_is_met():
    concepts = [concept(name, size, start=size) for name, size in zip("ABCDE", [5, 6, 7, 8, 9])]

    merged = merge_down_to(concepts, max_concepts=2)

    assert len(merged) == 2
    assert (
        " ".join(c.content for c in merged).split() == " ".join(c.content for c in concepts).split()
    )


def test_merging_keeps_passages_in_source_order():
    pages = [
        "Primary keys\nA primary key identifies each row.",  # A
        "Foreign keys\nShort.",  # B: sits between the two primary key sections
        "Back to primary keys\nA primary key is never empty.",  # C: revisits A
        "Indexes\n" + "An index speeds up lookups in a large table. " * 5,  # D: long
    ]
    marks = [
        mark(1, "Primary keys", "Primary keys"),
        mark(3, "Foreign keys", "Foreign keys"),
        mark(5, "Back to primary", "Primary keys"),
        mark(7, "Indexes", "Indexes"),
    ]

    result = segment(pages, marks, key_terms={}, max_concepts=2)

    merged = result.concepts[0]
    assert merged.title == "Primary keys"
    assert merged.content == "\n\n".join(pages[:3])  # A, B, C: not A, C, B
