import pytest

from bybe.importing.exceptions import UngroundedConceptException
from bybe.importing.grounding import check_grounding, passages_of

MODULE = (
    "Primary keys\nA primary key identifies each row.\n\n"
    "Foreign keys\nA foreign key points to a primary key.\n\n"
    "Back to primary keys\nA primary key is never empty."
)


def concept(content, key_terms=()):
    return {"content": content, "key_terms": list(key_terms)}


def rejection(concepts):
    """Run the guard and return the error it raises."""
    with pytest.raises(UngroundedConceptException) as caught:
        check_grounding(MODULE, concepts)
    return caught.value


def test_passages_are_split_at_blank_lines():
    content = "First passage\nstill first\n\nSecond\n  \nThird\r\n\r\nFourth\n\n\n"

    assert passages_of(content) == ["First passage\nstill first", "Second", "Third\r", "Fourth"]


def test_accepts_a_concept_that_is_one_exact_passage():
    check_grounding(MODULE, [concept("Foreign keys\nA foreign key points to a primary key.")])


def test_accepts_a_grouped_concept_made_of_passages_from_different_places():
    grouped = (
        "Primary keys\nA primary key identifies each row.\n\n"
        "Back to primary keys\nA primary key is never empty."
    )

    check_grounding(MODULE, [concept(grouped, key_terms=["primary key"])])


def test_ignores_case_spacing_line_endings_and_curly_quotes():
    module = "It\u2019s a \u201cprimary key\u201d.\nEach row has one."
    content = 'it\'s a  "Primary Key".\r\nEach   row has one.'

    check_grounding(module, [concept(content, key_terms=["PRIMARY KEY"])])


def test_rejects_invented_text():
    error = rejection([concept("A primary key can be any colour you like.")])

    assert error.error_code == "UNGROUNDED_CONCEPT"
    assert "Concept 1" in error.message


def test_rejects_a_concept_when_one_of_its_passages_is_invented():
    content = "Primary keys\nA primary key identifies each row.\n\nKeys are sorted alphabetically."

    error = rejection([concept("Foreign keys"), concept(content)])

    assert error.error_code == "UNGROUNDED_CONCEPT"
    assert "Concept 2" in error.message


def test_rejects_a_concept_with_no_text():
    assert rejection([concept("  \n\n  ")]).error_code == "UNGROUNDED_CONCEPT"


def test_rejects_a_key_term_that_is_not_in_the_concepts_own_text():
    content = "Primary keys\nA primary key identifies each row."

    error = rejection([concept(content, key_terms=["primary key", "foreign key"])])

    assert error.error_code == "UNGROUNDED_KEY_TERM"
    assert "foreign key" in error.message


def test_rejects_an_empty_key_term():
    content = "Primary keys\nA primary key identifies each row."

    assert rejection([concept(content, key_terms=["  "])]).error_code == "UNGROUNDED_KEY_TERM"
