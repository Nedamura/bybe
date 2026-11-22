import re
from collections import Counter
from dataclasses import dataclass

from bybe.importing.cs_it_terms import CS_IT_TERMS
from bybe.importing.text_validator import count_words


@dataclass
class DomainResult:
    """Whether study material belongs to CS/IT, and why."""

    is_cs_it: bool
    reason: str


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


class KeywordDomainClassifier:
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
        return DomainResult(is_cs_it=is_cs_it, reason=reason)
