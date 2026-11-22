from bybe.importing.exceptions import UnreadableDocumentException


def count_words(text):
    """Count words by splitting on whitespace (spaces, tabs, new lines)."""
    return len(text.split())


def validate_word_count(text, min_words, max_words):
    """Return the word count, or raise UnreadableDocumentException if it is out of range."""
    word_count = count_words(text)

    if word_count < min_words:
        raise UnreadableDocumentException(
            "TOO_FEW_WORDS",
            f"Found {word_count:,} words. Study material needs at least {min_words:,} words.",
        )

    if word_count > max_words:
        raise UnreadableDocumentException(
            "TOO_MANY_WORDS",
            f"Found {word_count:,} words. The limit is {max_words:,} words.",
        )

    return word_count

