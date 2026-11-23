"""Check that concepts are made only of the module's own text before saving (DEC-021).

A concept's content is one or more exact passages separated by a blank line. Each passage must
appear in the module text, and each key term must appear in its concept's text. Comparisons
ignore case, spacing, line breaks, curly quotes and long dashes (the same `squash` as splitting).
"""

import re

from bybe.importing.exceptions import UngroundedConceptException
from bybe.importing.segmentation import squash

BLANK_LINE = re.compile(r"\n\s*\n")  # a line break, optional spaces or line breaks, a line break


def passages_of(content):
    """Split concept content at blank lines into its non-empty passages."""
    return [passage for passage in BLANK_LINE.split(content) if passage.strip()]


def check_grounding(module_content, concepts):
    """Raise UngroundedConceptException unless every concept is grounded in the module text.

    concepts is a list of dicts with "content" (str) and "key_terms" (list of str).
    """
    module_text = squash(module_content)
    for position, concept in enumerate(concepts, start=1):
        passages = passages_of(concept["content"])
        if not passages or any(squash(passage) not in module_text for passage in passages):
            raise UngroundedConceptException(
                "UNGROUNDED_CONCEPT",
                f"Concept {position} contains text that isn't in the study material.",
            )

        concept_text = squash(concept["content"])
        for term in concept["key_terms"]:
            if not squash(term) or squash(term) not in concept_text:
                raise UngroundedConceptException(
                    "UNGROUNDED_KEY_TERM",
                    f"Concept {position} has a key term that isn't in its text: {term}",
                )
