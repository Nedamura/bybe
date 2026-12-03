"""Tests for the free checks on a student's explanation (Tier 1, DEC-028)."""

import pytest

from bybe.lessons.exceptions import ExplanationRejected
from bybe.lessons.free_checks import (
    CheckedExplanation,
    check_explanation,
    check_length,
    check_not_copied,
    copied_share,
    has_not_allowed_words,
    sanitize,
)

CONFIG = {
    "LESSON_MIN_WORDS": 25,
    "LESSON_REPLY_MIN_WORDS": 3,
    "LESSON_MAX_WORDS": 600,
    "COPY_PHRASE_WORDS": 3,
    "COPY_MAX_SHARE": 0.40,
    "COPY_CHECK_MIN_WORDS": 12,
}

NOTES = (
    "Stacks\n"
    "A stack is a collection where the last item added is the first one removed.\n"
    "This rule is called last in, first out (LIFO).\n"
    "Push adds an item to the top of the stack.\n"
    "Pop removes the item at the top of the stack.\n"
    "Peek looks at the top item without removing it.\n"
    "Examples\n"
    "Undo history\n"
    "Browser back button\n"
    "Stacks are used for function calls, undo features, and checking brackets."
)

OWN_WORDS = (
    "Think of a pile of plates. You can only put a new plate on top, and when you take one "
    "you take the top one too. So whatever went in most recently comes out first. Adding is "
    "called push, taking off is called pop, and peek just lets you look at the top plate."
)

COPIED = (
    "A stack is a collection where the last item added is the first one removed. This rule is "
    "called last in, first out. Push adds an item to the top of the stack. Pop removes the "
    "item at the top of the stack."
)

# Copied sentences picked from different parts of the notes, skipping the lines in between
STITCHED_COPY = (
    "A stack is a collection where the last item added is the first one removed. Push adds an "
    "item to the top of the stack. Stacks are used for function calls, undo features, and "
    "checking brackets."
)

FILLER = "Lino the duck is listening while I explain this idea in my own simple words today."


def long_enough(text):
    """Pad a short text with harmless words so it passes the length check."""
    return f"{text} {FILLER} {FILLER}"


def rejection(explanation, notes=NOTES):
    with pytest.raises(ExplanationRejected) as error:
        check_explanation(explanation, notes, CONFIG)
    return error.value


# ---------------------------------------------------------------- sanitize


def test_sanitize_removes_invisible_characters():
    assert sanitize("pri\u200bmary\u00ad key\ufeff") == "primary key"
    assert sanitize("a\u202eb\u2066c") == "abc"  # text-direction marks
    assert sanitize("bell\x07 sound") == "bell sound"  # other control characters


def test_sanitize_tidies_spaces_but_keeps_paragraphs():
    assert sanitize("  a   b\t c  \r\n  d  ") == "a b c\nd"
    assert sanitize("one\n\n\n\n\ntwo") == "one\n\ntwo"


def test_sanitize_keeps_the_students_characters():
    assert sanitize("Binary search is O(log n), not O(n²).") == (
        "Binary search is O(log n), not O(n²)."
    )


# ---------------------------------------------------------------- length


def test_length_limits_are_inclusive():
    assert check_length("word " * 25, min_words=25, max_words=600) == 25
    assert check_length("word " * 600, min_words=25, max_words=600) == 600


def test_too_short_says_how_many_words_were_written():
    error = rejection("word " * 24)

    assert error.error_code == "TOO_SHORT"
    assert error.message == "Please write at least 25 words (you wrote 24)."


def test_too_long_says_how_many_words_were_written():
    error = rejection("word " * 601)

    assert error.error_code == "TOO_LONG"
    assert error.message == "Please keep it to 600 words or fewer (you wrote 601)."


def test_words_are_counted_after_sanitizing():
    # "word\u200bword" is one word once the invisible space is removed
    error = rejection("word\u200bword " * 24)

    assert error.error_code == "TOO_SHORT"
    assert "you wrote 24" in error.message


# ---------------------------------------------------------------- not-allowed words


@pytest.mark.parametrize(
    "text",
    ["what the fuck", "This is SHIT", "this is sh1t", "what an @ss", "shit!", "wtf is this"],
)
def test_finds_not_allowed_words(text):
    assert has_not_allowed_words(text)


@pytest.mark.parametrize(
    "text",
    [
        "A class has methods.",
        "The assessment uses Dickens as an example.",
        "Assign the value, then pass it.",
        "A compass, a glass, and a cocktail.",
        "Passive scrap data in a shiitake database.",
    ],
)
def test_allows_ordinary_words_that_contain_a_not_allowed_word(text):
    assert not has_not_allowed_words(text)


def test_rejects_not_allowed_words_without_repeating_them():
    error = rejection(long_enough("A stack is shit."))

    assert error.error_code == "NOT_ALLOWED_WORDS"
    assert "shit" not in error.message.lower()


# ---------------------------------------------------------------- copy check


def test_explanation_in_own_words_shares_few_phrases():
    assert copied_share(OWN_WORDS, NOTES, phrase_words=3) < 0.1


def test_copied_text_shares_most_phrases():
    assert copied_share(COPIED, NOTES, phrase_words=3) > 0.8


def test_rejects_copied_text():
    error = rejection(COPIED)

    assert error.error_code == "COPIED"
    assert "own words" in error.message


def test_rejects_copy_stitched_from_different_parts_of_the_notes():
    assert rejection(STITCHED_COPY).error_code == "COPIED"


def test_allows_a_short_quote_inside_an_explanation_in_own_words():
    quoted = f"{OWN_WORDS} My notes call this last in, first out."

    result = check_explanation(quoted, NOTES, CONFIG)

    assert result.text == quoted


def test_copy_limit_is_reached_at_exactly_the_maximum_share():
    concept = "red green blue yellow"
    # 5 phrases of 3 words, and the first 2 are in the concept: a share of exactly 0.4
    explanation = "red green blue yellow pink purple orange"
    assert copied_share(explanation, concept, phrase_words=3) == pytest.approx(0.4)

    with pytest.raises(ExplanationRejected):
        check_not_copied(explanation, concept, phrase_words=3, max_share=0.40)
    check_not_copied(explanation, concept, phrase_words=3, max_share=0.41)  # no error


def test_copy_check_ignores_case_and_punctuation():
    shouted = COPIED.upper().replace(".", "!!").replace(",", "")

    assert copied_share(shouted, NOTES, phrase_words=3) > 0.8


def test_text_with_fewer_words_than_a_phrase_shares_nothing():
    assert copied_share("stack", NOTES, phrase_words=3) == 0.0


# ---------------------------------------------------------------- the concept's names (DEC-028 amendment)

DATA_NOTES = "A data structure is a way to store and organize data so that it can be used efficiently."
# The project owner's own definition, rejected as copied before the amendment (2026-12-03)
OWN_DEFINITION = "a data structure is a way to represent, manipulate, and store data"
NAMES = ["Data Structures and Algorithms Fundamentals", "data structure", "algorithm"]


def test_an_own_definition_that_names_the_concept_was_called_copied_without_names():
    # 5 of its 10 phrases are in the notes, 3 of them only because they say "data structure"
    assert copied_share(OWN_DEFINITION, DATA_NOTES, phrase_words=3) == pytest.approx(0.5)


def test_phrases_with_the_concepts_names_are_not_counted():
    # Left: 7 phrases without "data structure"; "is a way" and "a way to" are in the notes
    assert copied_share(OWN_DEFINITION, DATA_NOTES, 3, NAMES) == pytest.approx(2 / 7)

    result = check_explanation(OWN_DEFINITION, DATA_NOTES, CONFIG, reply=True, names=NAMES)

    assert result.text == OWN_DEFINITION


def test_a_sentence_pasted_from_the_notes_is_still_copied_with_names():
    with pytest.raises(ExplanationRejected) as rejected:
        check_explanation(DATA_NOTES, DATA_NOTES, CONFIG, reply=True, names=NAMES)

    assert rejected.value.error_code == "COPIED"
    assert copied_share(DATA_NOTES, DATA_NOTES, 3, NAMES) == 1.0


def test_names_match_whole_words_case_and_a_final_s_ignored():
    plural = "Data Structures is a way"
    assert copied_share(plural, DATA_NOTES, 3, ["data structure"]) == pytest.approx(1.0)  # "is a way"
    assert copied_share(plural, DATA_NOTES, 3, ["DATA STRUCTURES"]) == pytest.approx(1.0)
    # Part of a word is not a name: "data" does not name "database", so all 3 phrases count
    assert copied_share("a database is a way", DATA_NOTES, 3, ["data"]) == pytest.approx(1 / 3)
    assert copied_share("a database is a way", DATA_NOTES, 3, ["database"]) == pytest.approx(1.0)


def test_nothing_is_copied_when_every_phrase_names_the_concept():
    assert copied_share("a data structure", DATA_NOTES, 3, ["data structure"]) == 0.0


# ---------------------------------------------------------------- all checks together


def test_returns_the_sanitized_text_and_its_word_count():
    result = check_explanation(f"  {OWN_WORDS}\u200b  ", NOTES, CONFIG)

    assert result == CheckedExplanation(text=OWN_WORDS, word_count=len(OWN_WORDS.split()))


def test_checks_run_in_order_length_then_words_then_copying():
    assert rejection("shit " * 3).error_code == "TOO_SHORT"
    assert rejection(f"{COPIED} shit").error_code == "NOT_ALLOWED_WORDS"


# ---------------------------------------------------------------- replies (DEC-033 item 4)


def test_a_reply_needs_only_three_words():
    assert check_explanation("From the top.", NOTES, CONFIG, reply=True).word_count == 3

    with pytest.raises(ExplanationRejected) as rejected:
        check_explanation("From the top.", NOTES, CONFIG)  # a first explanation needs 25
    assert rejected.value.error_code == "TOO_SHORT"


def test_a_two_word_reply_is_too_short():
    with pytest.raises(ExplanationRejected) as rejected:
        check_explanation("The top.", NOTES, CONFIG, reply=True)
    assert rejected.value.message == "Please write at least 3 words (you wrote 2)."


def test_a_reply_still_has_no_rude_words():
    with pytest.raises(ExplanationRejected) as rejected:
        check_explanation("It is the shit top one.", NOTES, CONFIG, reply=True)
    assert rejected.value.error_code == "NOT_ALLOWED_WORDS"

