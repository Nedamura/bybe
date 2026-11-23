from bybe.importing.offline_draft import (
    clean_bookmark_title,
    is_heading,
    meaningful_bookmarks,
    offline_draft,
)
from bybe.importing.segmentation import join_pages


def page(heading, words):
    """A page with a heading line and then `words` filler words."""
    return heading + "\n" + " ".join(["word"] * words)


def draft(pages, bookmarks=(), target_words=100, max_concepts=30):
    return offline_draft(pages, list(bookmarks), max_concepts, target_words)


def test_clean_bookmark_title_removes_slide_numbers_and_rejects_useless_names():
    assert clean_bookmark_title("Slide 2: What is a Relational Model?") == (
        "What is a Relational Model?"
    )
    assert clean_bookmark_title("Slide 3") == ""
    assert clean_bookmark_title("one two three four five six seven eight nine ten eleven") == ""


def test_meaningful_bookmarks_skip_repeats_and_pages_outside_the_material():
    bookmarks = [
        ("Slide 1: Keys", 1),
        ("Slide 2: Keys", 2),
        ("Slide 3", 3),
        ("Slide 4: Joins", 4),
        ("Slide 9: Lost", 9),
    ]

    assert meaningful_bookmarks(bookmarks, page_count=5) == {1: "Keys", 4: "Joins"}


def test_is_heading_accepts_short_capitalised_lines_only():
    assert is_heading("Primary Keys")
    assert is_heading("2. NoSQL DBMS")
    assert not is_heading("statements")
    assert not is_heading("- subtraction")
    assert not is_heading("A primary key is a column that uniquely identifies each row here")


def test_pages_are_grouped_into_chunks_of_about_the_target_size():
    pages = [page(f"Topic {n}", 60) for n in range(1, 7)]  # 6 pages of about 62 words

    result = draft(pages, target_words=100)

    assert [concept.pages for concept in result.concepts] == [[1, 2], [3, 4], [5, 6]]
    assert [concept.title for concept in result.concepts] == ["Topic 1", "Topic 3", "Topic 5"]


def test_concepts_are_exact_text_and_nothing_is_left_out():
    pages = [page(f"Topic {n}", 60) for n in range(1, 7)]

    result = draft(pages, target_words=100)

    text = join_pages(pages)
    assert all(concept.content in text for concept in result.concepts)
    assert "\n\n".join(concept.content for concept in result.concepts) == text
    assert result.skipped == []
    assert result.offline_mode is True


def test_a_chunk_breaks_and_takes_its_title_at_a_bookmark_once_half_full():
    pages = [page("Intro", 60), page("Keys", 20), page("More keys", 20), page("Joins", 20)]
    bookmarks = [("Slide 2: Primary Keys", 2), ("Slide 4: Table Joins", 4)]

    result = draft(pages, bookmarks, target_words=100)

    assert [concept.title for concept in result.concepts] == ["Intro", "Primary Keys"]
    assert [concept.pages for concept in result.concepts] == [[1], [2, 3, 4]]


def test_without_a_heading_the_title_names_the_pages():
    pages = ["statements continue here\n" + " ".join(["word"] * 60)] * 2

    result = draft(pages, target_words=200)

    assert result.concepts[0].title == "Pages 1-2"


def test_a_tiny_last_chunk_joins_the_one_before():
    pages = [page("One", 100), page("Two", 100), page("Three", 10)]

    result = draft(pages, target_words=100)

    assert [concept.pages for concept in result.concepts] == [[1], [2, 3]]


def test_pasted_text_is_grouped_by_paragraph():
    text = "\n\n".join(f"Paragraph {n}\n" + " ".join(["word"] * 60) for n in range(1, 5))

    result = draft([text], target_words=100)

    assert [concept.title for concept in result.concepts] == ["Paragraph 1", "Paragraph 3"]
    assert "\n\n".join(concept.content for concept in result.concepts) == text


def test_key_terms_come_from_the_dictionary_and_appear_in_the_text():
    pages = ["Keys\nA primary key and a foreign key link two tables in SQL."]

    result = draft(pages, target_words=100)

    assert set(result.concepts[0].key_terms) == {"primary key", "foreign key", "sql"}


def test_the_suggested_title_is_the_first_heading():
    result = draft(["introduction\nDatabase Keys\n" + " ".join(["word"] * 50)])

    assert result.suggested_title == "Database Keys"


def test_too_many_chunks_are_merged_down_to_the_limit():
    pages = [page(f"Topic {n}", 100) for n in range(1, 11)]

    result = draft(pages, target_words=100, max_concepts=4)

    assert len(result.concepts) == 4


def test_empty_material_gives_no_concepts():
    assert draft([""]).concepts == []
