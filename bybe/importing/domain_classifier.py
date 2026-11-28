import logging
import re
from abc import ABC, abstractmethod
from collections import Counter
from dataclasses import dataclass

from bybe.ai.exceptions import AIServiceUnavailable
from bybe.importing.cs_it_terms import CS_IT_TERMS
from bybe.importing.exceptions import OffTopicMaterialException
from bybe.importing.subject_areas import GENERAL_COMPUTING, guess_subject_area
from bybe.importing.text_validator import count_words


logger = logging.getLogger(__name__)

OFF_TOPIC_MESSAGE = (
    "This doesn't look like computer science or IT material. "
    "Bybe works with CS and IT topics, so please try a different file or text."
)


@dataclass
class DomainResult:
    """Whether study material belongs to CS/IT, why, and which check decided."""

    is_cs_it: bool
    reason: str
    checked_by: str  # "gemini" or "keyword"
    subject_area: str = GENERAL_COMPUTING  # suggested for titles (DEC-029)


class DomainClassifier(ABC):
    """The shape every domain classifier shares: classify(text) returns a DomainResult."""

    @abstractmethod
    def classify(self, text):
        """Return a DomainResult for the text."""


def build_term_pattern(terms):
    """Make one search pattern that finds any term as a whole word or phrase."""
    longest_first = sorted(set(terms), key=len, reverse=True)
    choices = "|".join(re.escape(term) for term in longest_first)
    return re.compile(rf"(?<![\w+#])({choices})(?:e?s)?(?![\w+#])")


TERM_PATTERN = build_term_pattern(CS_IT_TERMS)


def normalize_for_matching(text):
    """Lowercase, turn hyphens into spaces, and squeeze runs of whitespace into one space."""
    return " ".join(text.lower().replace("-", " ").split())


def find_cs_it_terms(text):
    """Count how many times each CS/IT term appears in the text."""
    return Counter(TERM_PATTERN.findall(normalize_for_matching(text)))


class KeywordDomainClassifier(DomainClassifier):
    """Decides whether text is CS/IT by counting dictionary terms. Works offline."""

    def __init__(self, min_distinct_terms, min_term_share):
        self.min_distinct_terms = min_distinct_terms
        self.min_term_share = min_term_share

    def classify(self, text):
        """Return a DomainResult for the text."""
        found = find_cs_it_terms(text)
        distinct_terms = len(found)
        term_share = sum(found.values()) / max(count_words(text), 1)

        is_cs_it = (
            distinct_terms >= self.min_distinct_terms
            or term_share >= self.min_term_share
        )
        reason = (
            f"CS/IT terms found: {distinct_terms} different, "
            f"making up {term_share:.1%} of the words."
        )
        return DomainResult(
            is_cs_it=is_cs_it,
            reason=reason,
            checked_by="keyword",
            subject_area=guess_subject_area(text),
        )


class FallbackDomainClassifier(DomainClassifier):
    """Asks the main classifier (Gemini) first, and the backup (keywords) if Gemini is unavailable."""

    def __init__(self, main, backup):
        self.main = main
        self.backup = backup

    def classify(self, text):
        """Return the main classifier's result, or the backup's when the main one can't answer."""
        try:
            return self.main.classify(text)
        except AIServiceUnavailable:
            logger.info("Gemini is unavailable for the domain check, so the keyword check is used.")
            return self.backup.classify(text)


def check_domain(classifier, text):
    """Return the DomainResult, or raise OffTopicMaterialException if the text is not CS/IT."""
    result = classifier.classify(text)
    if not result.is_cs_it:
        logger.info("Material rejected as off-topic (%s): %s", result.checked_by, result.reason)
        raise OffTopicMaterialException("OFF_TOPIC", OFF_TOPIC_MESSAGE)
    return result
