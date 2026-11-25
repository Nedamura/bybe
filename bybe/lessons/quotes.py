"""Checking that a quote Gemini gives really appears in a text (DEC-028).

Gemini sometimes changes spacing or adds a colon or bullet when it quotes, so quotes are compared
ignoring case, spaces, punctuation, and look-alike characters.
"""

from bybe.importing.segmentation import squash

MIN_QUOTE_CHARACTERS = 2  # short terms such as "PK" still count


def letters_and_digits(text):
    """The text's letters and digits only, lowercased, with look-alike characters unified."""
    return "".join(ch for ch in squash(text) if ch.isalnum())


def quote_found(quote, text):
    """Does the quote appear in the text?"""
    wanted = letters_and_digits(quote)
    return len(wanted) >= MIN_QUOTE_CHARACTERS and wanted in letters_and_digits(text)
