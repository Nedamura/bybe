"""Turn study material into a concept preview (DEC-021): CS/IT check, then split. Saves nothing."""

import os
from dataclasses import dataclass, field

from bybe.ai.gemini_client import create_gemini_client
from bybe.ai.gemini_domain_classifier import GeminiDomainClassifier
from bybe.ai.gemini_segmenter import AnswerCache, GeminiSegmenter
from bybe.importing.domain_classifier import (
    FallbackDomainClassifier,
    KeywordDomainClassifier,
    check_domain,
)
from bybe.importing.offline_draft import FallbackSegmenter
from bybe.importing.reading import reading_blocks
from bybe.importing.segmentation import TITLE_MAX_LENGTH, join_pages
from bybe.importing.text_validator import count_words


@dataclass
class StudyMaterial:
    """Extracted material, ready to analyse."""

    source: str  # "pdf" or "text"
    filename: str | None
    pages: list[str]
    bookmarks: list[tuple[str, int]] = field(default_factory=list)
    # How each PDF line looked, for the notes' reading version (DEC-041); empty for pasted text,
    # whose reading version is guessed from the text alone
    line_styles: dict = field(default_factory=dict)

    @property
    def text(self):
        return join_pages(self.pages)


def title_from_filename(filename):
    """Turn "Week-4_Relational-Model.pdf" into "Week 4 Relational Model"."""
    name = os.path.splitext(filename)[0].replace("_", " ").replace("-", " ")
    return " ".join(name.split())[:TITLE_MAX_LENGTH]


class ModuleImporter:
    """Checks that material is CS/IT, splits it into concepts, and builds the preview."""

    def __init__(self, domain_classifier, segmenter):
        self.domain_classifier = domain_classifier
        self.segmenter = segmenter

    def analyze(self, material):
        """Return the preview dictionary, or raise OffTopicMaterialException."""
        domain = check_domain(self.domain_classifier, material.text)
        result = self.segmenter.split(material.pages, material.bookmarks)

        return {
            "source": material.source,
            "filename": material.filename,
            "word_count": count_words(material.text),
            "text": material.text,
            "suggested_title": suggested_title(material, result),
            "domain": {"checked_by": domain.checked_by, "reason": domain.reason},
            "subject_area": domain.subject_area,  # suggested; the student can change it
            "offline_mode": result.offline_mode,
            "concepts": [
                {
                    "position": position,
                    "title": concept.title,
                    "content": concept.content,
                    "key_terms": concept.key_terms,
                    "pages": concept.pages,
                    # The same words arranged for reading in the concept pop-up (DEC-041), or None
                    "reading": reading_blocks(
                        concept.content, material.line_styles, material.text
                    ),
                }
                for position, concept in enumerate(result.concepts, start=1)
            ],
            "skipped": [{"content": part.content, "pages": part.pages} for part in result.skipped],
        }


def suggested_title(material, result):
    """Gemini's title; for an offline PDF draft, the file name (DEC-021)."""
    from_filename = title_from_filename(material.filename) if material.filename else ""
    if result.offline_mode and from_filename:
        return from_filename
    return result.suggested_title or from_filename


def create_module_importer(config):
    """Build the importer from the app settings. Without Gemini, the offline fallbacks are used."""
    domain_classifier = FallbackDomainClassifier(
        main=GeminiDomainClassifier(
            create_gemini_client(config, "GEMINI_DOMAIN_MODEL"),
            sample_words=config["DOMAIN_SAMPLE_WORDS"],
        ),
        backup=KeywordDomainClassifier(
            min_distinct_terms=config["DOMAIN_MIN_DISTINCT_TERMS"],
            min_term_share=config["DOMAIN_MIN_TERM_SHARE"],
        ),
    )
    segmenter = FallbackSegmenter(
        GeminiSegmenter(
            create_gemini_client(config, "GEMINI_SEGMENT_MODEL"),
            max_concepts=config["MAX_CONCEPTS_PER_MODULE"],
            cache=AnswerCache(max_entries=config["SEGMENT_CACHE_SIZE"]),
        ),
        max_concepts=config["MAX_CONCEPTS_PER_MODULE"],
        offline_words=config["OFFLINE_DRAFT_WORDS"],
    )
    return ModuleImporter(domain_classifier, segmenter)
