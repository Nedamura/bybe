"""Tier 1: free checks on a student's explanation, run on our server before Gemini (DEC-028).

The checks run in this order, and the first one that fails rejects the explanation:
1. too short or too long
2. words that are not allowed
3. copied from the concept's text

Nothing here sends a request to Gemini, so a rejected explanation costs nothing.
"""

import re
import unicodedata
from dataclasses import dataclass

from bybe.importing.segmentation import LOOK_ALIKE_CHARACTERS
from bybe.importing.text_validator import count_words
from bybe.lessons.exceptions import ExplanationRejected
from bybe.lessons.not_allowed_words import NOT_ALLOWED_WORDS

# Characters that can't be seen but can hide inside text: zero-width spaces and joiners,
# soft hyphens, text-direction marks, and the byte order mark
INVISIBLE_CHARACTERS = re.compile(
    r"[\u00ad\u200b-\u200f\u202a-\u202e\u2060-\u2064\u2066-\u2069\ufeff]"
)
LINE_BREAKS = re.compile(r"\r\n|\r|\u2028|\u2029")
EXTRA_BLANK_LINES = re.compile(r"\n{3,}")

# Look-alike spellings of letters, such as "sh1t" or "@ss", for the not-allowed words check
LETTER_LOOK_ALIKES = str.maketrans("013457@$", "oieastas")


@dataclass
class CheckedExplanation:
    """An explanation that passed every free check."""

    text: str  # the sanitised text, as the student wrote it
    word_count: int


def sanitize(text):
    """Remove invisible characters and tidy whitespace, keeping paragraph breaks."""
    text = LINE_BREAKS.sub("\n", text).replace("\t", " ")
    text = INVISIBLE_CHARACTERS.sub("", text)
    text = "".join(ch for ch in text if ch == "\n" or unicodedata.category(ch) != "Cc")
    lines = [" ".join(line.split()) for line in text.split("\n")]
    return EXTRA_BLANK_LINES.sub("\n\n", "\n".join(lines)).strip()


def comparable(text):
    """Lowercase text with look-alike characters unified, for comparing. Never shown or saved."""
    return unicodedata.normalize("NFKC", text).translate(LOOK_ALIKE_CHARACTERS).lower()


def check_length(text, min_words, max_words):
    """Return the word count, or raise ExplanationRejected if it is out of range."""
    word_count = count_words(text)

    if word_count < min_words:
        raise ExplanationRejected(
            "TOO_SHORT", f"Please write at least {min_words} words (you wrote {word_count})."
        )

    if word_count > max_words:
        raise ExplanationRejected(
            "TOO_LONG", f"Please keep it to {max_words} words or fewer (you wrote {word_count})."
        )

    return word_count


def has_not_allowed_words(text):
    """Does the text contain a not-allowed word, as a whole word?"""
    words = re.findall(r"[a-z0-9@$]+", comparable(text))
    return any(word.translate(LETTER_LOOK_ALIKES) in NOT_ALLOWED_WORDS for word in words)


def check_allowed_words(text):
    """Raise ExplanationRejected if the text contains a not-allowed word."""
    if has_not_allowed_words(text):
        raise ExplanationRejected(
            "NOT_ALLOWED_WORDS",
            "Please keep your explanation respectful and remove any rude words.",
        )


def words_of(text):
    """The text's words, lowercase, for comparing: "A data-structure" -> ["a", "data", "structure"]."""
    return re.findall(r"[a-z0-9]+", comparable(text))


def phrases(text, phrase_words):
    """Every run of phrase_words words in the text, such as ("a", "primary", "key")."""
    words = words_of(text)
    return [tuple(words[i : i + phrase_words]) for i in range(len(words) - phrase_words + 1)]


def singular(word):
    """The word without a final "s", so "structures" and "structure" match as names."""
    return word[:-1] if len(word) > 3 and word.endswith("s") else word


def naming_positions(words, names):
    """The positions of the words that are part of a name (the concept's title or a key term),
    matched as whole words, ignoring a final "s"."""
    marked = set()
    plain = [singular(word) for word in words]
    for name in names:
        name_words = [singular(word) for word in words_of(name)]
        size = len(name_words)
        if size == 0:
            continue
        for start in range(len(plain) - size + 1):
            if plain[start : start + size] == name_words:
                marked.update(range(start, start + size))
    return marked


def copied_share(explanation, concept_text, phrase_words, names=()):
    """The share (0 to 1) of the explanation's phrases that also appear in the concept's text.

    Phrases that include one of the names (the concept's title and key terms) are not counted
    (DEC-028 amendment, 2026-12-03): a student has to say "data structure" to explain it, so
    "a data structure is" in the notes and in the explanation is not copying.
    """
    words = words_of(explanation)
    named = naming_positions(words, names)
    explanation_phrases = [
        tuple(words[i : i + phrase_words])
        for i in range(len(words) - phrase_words + 1)
        if not named.intersection(range(i, i + phrase_words))
    ]
    if not explanation_phrases:
        return 0.0
    concept_phrases = set(phrases(concept_text, phrase_words))
    found = sum(1 for phrase in explanation_phrases if phrase in concept_phrases)
    return found / len(explanation_phrases)


def check_not_copied(explanation, concept_text, phrase_words, max_share, names=()):
    """Raise ExplanationRejected if too much of the explanation is copied from the concept."""
    if copied_share(explanation, concept_text, phrase_words, names) >= max_share:
        raise ExplanationRejected(
            "COPIED",
            "This looks copied from your notes. Try explaining it in your own words.",
        )


def check_explanation(explanation, concept_text, config, reply=False, max_words=None, names=()):
    """Run every free check on an explanation, in order. Returns a CheckedExplanation.

    reply: True for a reply in a Teach Lino conversation (an answer to Lino's question), which
    has a lower minimum than the first explanation (DEC-033 item 4).
    max_words: a lower maximum than LESSON_MAX_WORDS, such as Jargon Buster's (DEC-042).
    names: the concept's title and key terms, which the copy check doesn't count as copying.
    config holds the limits (the app's config): LESSON_MIN_WORDS, LESSON_REPLY_MIN_WORDS,
    LESSON_MAX_WORDS, COPY_PHRASE_WORDS, COPY_MAX_SHARE, and COPY_CHECK_MIN_WORDS.
    """
    text = sanitize(explanation)
    min_words = config["LESSON_REPLY_MIN_WORDS"] if reply else config["LESSON_MIN_WORDS"]
    word_count = check_length(text, min_words, max_words or config["LESSON_MAX_WORDS"])
    check_allowed_words(text)
    # A few words have too few phrases to judge: "rows and tables" may well be in the notes
    if word_count >= config["COPY_CHECK_MIN_WORDS"]:
        check_not_copied(
            text, concept_text, config["COPY_PHRASE_WORDS"], config["COPY_MAX_SHARE"], names
        )
    return CheckedExplanation(text=text, word_count=word_count)
