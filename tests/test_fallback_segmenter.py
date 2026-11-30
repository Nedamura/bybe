import pytest

from bybe.ai.exceptions import AIServiceUnavailable
from bybe.importing.offline_draft import FallbackSegmenter
from bybe.importing.segmentation import DraftConcept, Segmentation, join_pages

PAGES = [
    "Primary Keys\nA primary key identifies each row in a table.",
    "Foreign Keys\nA foreign key points to a primary key in another table.",
]

GEMINI_RESULT = Segmentation(
    concepts=[DraftConcept(title="Keys", content=join_pages(PAGES))],
    skipped=[],
    rejected_marks=0,
    suggested_title="Database Keys",
)


class FakeGeminiSegmenter:
    """Stands in for GeminiSegmenter: gives a fixed result or raises an error."""

    def __init__(self, result=None, error=None):
        self.result = result
        self.error = error
        self.calls = 0

    def split(self, pages):
        self.calls += 1
        if self.error:
            raise self.error
        return self.result


def make_splitter(result=None, error=None):
    return FallbackSegmenter(
        FakeGeminiSegmenter(result=result, error=error), max_concepts=30, offline_words=200
    )


def test_uses_gemini_when_it_answers():
    splitter = make_splitter(result=GEMINI_RESULT)

    result = splitter.split(PAGES, bookmarks=[])

    assert result is GEMINI_RESULT
    assert result.offline_mode is False


def test_uses_the_offline_draft_when_gemini_is_unavailable():
    splitter = make_splitter(error=AIServiceUnavailable("Gemini request failed."))

    result = splitter.split(PAGES, bookmarks=[("Slide 2: Foreign Keys", 2)])

    assert result.offline_mode is True
    assert [concept.title for concept in result.concepts] == ["Primary Keys"]
    assert result.concepts[0].content == join_pages(PAGES)


def test_does_not_hide_other_errors():
    splitter = make_splitter(error=ValueError("a bug"))

    with pytest.raises(ValueError):
        splitter.split(PAGES, bookmarks=[])


def test_notes_with_nothing_to_teach_are_not_split_offline_instead():
    from bybe.importing.exceptions import NothingToTeach

    splitter = make_splitter(error=NothingToTeach("NOTHING_TO_TEACH", "Nothing explains an idea."))

    # Gemini read the notes and found nothing to teach (DEC-034): no offline draft is made
    with pytest.raises(NothingToTeach):
        splitter.split(PAGES, bookmarks=[])
