import pytest

from bybe.importing.exceptions import UnreadableDocumentException
from bybe.importing.text_validator import count_words, validate_word_count


def test_count_words_splits_on_any_whitespace():
    assert count_words("hello   world\n\tagain") == 3


def test_count_words_of_empty_text_is_zero():
    assert count_words("") == 0
    assert count_words("   \n  ") == 0


def test_validate_word_count_returns_count_when_within_limits():
    text = "word " * 150
    assert validate_word_count(text, min_words=100, max_words=10_000) == 150


def test_validate_word_count_accepts_exact_limits():
    assert validate_word_count("word " * 100, min_words=100, max_words=200) == 100
    assert validate_word_count("word " * 200, min_words=100, max_words=200) == 200


def test_too_few_words_raises_error():
    with pytest.raises(UnreadableDocumentException) as error:
        validate_word_count("word " * 99, min_words=100, max_words=10_000)

    assert error.value.error_code == "TOO_FEW_WORDS"


def test_too_many_words_raises_error():
    with pytest.raises(UnreadableDocumentException) as error:
        validate_word_count("word " * 201, min_words=100, max_words=200)

    assert error.value.error_code == "TOO_MANY_WORDS"