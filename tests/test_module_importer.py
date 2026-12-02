import pytest

from bybe.importing.domain_classifier import DomainResult
from bybe.importing.exceptions import OffTopicMaterialException
from bybe.importing.module_importer import ModuleImporter, StudyMaterial, title_from_filename
from bybe.importing.segmentation import DraftConcept, Segmentation, SkippedPart

PAGES = ["Week 4 cover", "A primary key identifies each row."]

GEMINI_SPLIT = Segmentation(
    concepts=[
        DraftConcept(
            title="Primary keys",
            content="A primary key identifies each row.",
            key_terms=["primary key"],
            pages=[2],
        )
    ],
    skipped=[SkippedPart(content="Week 4 cover", pages=[1])],
    rejected_marks=0,
    suggested_title="Database Keys",
)

OFFLINE_SPLIT = Segmentation(
    concepts=[DraftConcept(title="Week 4 cover", content="\n\n".join(PAGES), pages=[1, 2])],
    skipped=[],
    rejected_marks=0,
    suggested_title="Week 4 cover",
    offline_mode=True,
)


class FakeClassifier:
    def __init__(self, is_cs_it):
        self.result = DomainResult(is_cs_it=is_cs_it, reason="A reason.", checked_by="gemini")

    def classify(self, text):
        return self.result


class FakeSegmenter:
    def __init__(self, result):
        self.result = result
        self.calls = []

    def split(self, pages, bookmarks):
        self.calls.append((pages, bookmarks))
        return self.result


def analyze(material, split=GEMINI_SPLIT, is_cs_it=True):
    segmenter = FakeSegmenter(split)
    importer = ModuleImporter(FakeClassifier(is_cs_it), segmenter)
    return importer.analyze(material), segmenter


def test_builds_the_preview_from_the_check_and_the_split():
    material = StudyMaterial("pdf", "keys.pdf", PAGES, bookmarks=[("Keys", 2)])

    preview, segmenter = analyze(material)

    assert preview["source"] == "pdf"
    assert preview["filename"] == "keys.pdf"
    assert preview["word_count"] == 9
    assert preview["text"] == "Week 4 cover\n\nA primary key identifies each row."
    assert preview["suggested_title"] == "Database Keys"
    assert preview["domain"] == {"checked_by": "gemini", "reason": "A reason."}
    assert preview["offline_mode"] is False
    assert preview["concepts"] == [
        {
            "position": 1,
            "title": "Primary keys",
            "content": "A primary key identifies each row.",
            "key_terms": ["primary key"],
            "pages": [2],
            # Guessed from the text, as no line styles were given (DEC-041)
            "reading": [{"type": "paragraph", "text": "A primary key identifies each row."}],
        }
    ]
    assert preview["skipped"] == [{"content": "Week 4 cover", "pages": [1]}]
    assert segmenter.calls == [(PAGES, [("Keys", 2)])]


def test_off_topic_material_is_rejected_before_splitting():
    segmenter = FakeSegmenter(GEMINI_SPLIT)
    importer = ModuleImporter(FakeClassifier(is_cs_it=False), segmenter)

    with pytest.raises(OffTopicMaterialException):
        importer.analyze(StudyMaterial("text", None, PAGES))

    assert segmenter.calls == []


def test_an_offline_pdf_draft_is_titled_from_the_file_name():
    material = StudyMaterial("pdf", "Week-4_Database-Keys.pdf", PAGES)

    preview, _ = analyze(material, split=OFFLINE_SPLIT)

    assert preview["offline_mode"] is True
    assert preview["suggested_title"] == "Week 4 Database Keys"


def test_offline_pasted_text_keeps_the_drafts_title():
    preview, _ = analyze(StudyMaterial("text", None, PAGES), split=OFFLINE_SPLIT)

    assert preview["suggested_title"] == "Week 4 cover"


def test_title_from_filename_tidies_the_name():
    assert title_from_filename("Week-4_The  Relational-Model.pdf") == "Week 4 The Relational Model"
