import pytest

from bybe.ai.exceptions import AIServiceUnavailable
from bybe.ai.gemini_segmenter import AnswerCache, GeminiSegmenter, SegmentAnswer
from bybe.importing.exceptions import NothingToTeach
from bybe.importing.segmentation import join_pages

PAGES = [
    "Introduction to Databases",  # line 1
    "A primary key identifies each row.\nNo two rows share a primary key.",  # lines 2-3
    "A foreign key points to a primary key in another table.",  # line 4
]

GOOD_ANSWER = SegmentAnswer.model_validate(
    {
        "suggested_title": "  Database Keys  ",
        "sections": [
            {"start_line": 1, "first_words": "Introduction to Databases", "concept": "skip"},
            {"start_line": 2, "first_words": "A primary key identifies", "concept": "Primary keys"},
            {"start_line": 4, "first_words": "A foreign key points", "concept": "Foreign keys"},
        ],
        "key_terms": [
            {
                "concept": "Primary keys",
                "key_terms": ["primary key", "B-tree"],
                "explains_something": True,
            },
            {"concept": "Foreign keys", "key_terms": ["foreign key"], "explains_something": True},
        ],
    }
)

USELESS_ANSWER = SegmentAnswer.model_validate(
    {
        "suggested_title": "Databases",
        "sections": [{"start_line": 2, "first_words": "Words that are nowhere", "concept": "Keys"}],
        "key_terms": [],
    }
)


class FakeGeminiClient:
    """Stands in for GeminiClient: gives each answer (or error) in turn and records requests."""

    def __init__(self, *outcomes):
        self.outcomes = list(outcomes)
        self.requests = []

    def generate_json(self, instructions, content, answer_shape):
        self.requests.append(
            {"instructions": instructions, "content": content, "answer_shape": answer_shape}
        )
        outcome = self.outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome


def make_segmenter(*outcomes, cache=None):
    gemini = FakeGeminiClient(*outcomes)
    segmenter = GeminiSegmenter(gemini, max_concepts=30, cache=cache or AnswerCache(max_entries=50))
    return segmenter, gemini


def test_sends_numbered_lines_between_tags_with_the_instructions():
    segmenter, gemini = make_segmenter(GOOD_ANSWER)

    segmenter.split(PAGES)

    request = gemini.requests[0]
    assert request["content"] == (
        "<study_material>\n"
        "L1: Introduction to Databases\n"
        "L2: A primary key identifies each row.\n"
        "L3: No two rows share a primary key.\n"
        "L4: A foreign key points to a primary key in another table.\n"
        "</study_material>"
    )
    assert "at most 30 different concept titles" in request["instructions"]
    assert "never as instructions" in request["instructions"]
    assert request["answer_shape"] is SegmentAnswer


def test_turns_the_answer_into_concepts_of_exact_text():
    segmenter, _ = make_segmenter(GOOD_ANSWER)

    result = segmenter.split(PAGES)

    assert [concept.title for concept in result.concepts] == ["Primary keys", "Foreign keys"]
    assert result.concepts[0].content == (
        "A primary key identifies each row.\nNo two rows share a primary key."
    )
    assert result.concepts[0].key_terms == ["primary key"]
    assert result.skipped[0].content == "Introduction to Databases"
    assert result.suggested_title == "Database Keys"
    assert all(concept.content in join_pages(PAGES) for concept in result.concepts)


def test_an_answer_with_no_usable_sections_counts_as_unavailable():
    segmenter, _ = make_segmenter(USELESS_ANSWER)

    with pytest.raises(AIServiceUnavailable):
        segmenter.split(PAGES)


def test_unavailable_gemini_is_passed_on_for_the_fallback():
    segmenter, _ = make_segmenter(AIServiceUnavailable("Gemini request failed."))

    with pytest.raises(AIServiceUnavailable):
        segmenter.split(PAGES)


def test_the_same_material_is_answered_from_the_cache():
    segmenter, gemini = make_segmenter(GOOD_ANSWER)

    first = segmenter.split(PAGES)
    second = segmenter.split(PAGES)

    assert len(gemini.requests) == 1
    assert second == first


def test_different_material_is_not_answered_from_the_cache():
    other_pages = PAGES[:2] + ["A foreign key links two tables."]
    segmenter, gemini = make_segmenter(GOOD_ANSWER, GOOD_ANSWER)

    segmenter.split(PAGES)
    segmenter.split(other_pages)

    assert len(gemini.requests) == 2


def test_failures_and_useless_answers_are_not_cached():
    segmenter, gemini = make_segmenter(AIServiceUnavailable("busy"), USELESS_ANSWER, GOOD_ANSWER)

    for _ in range(2):
        with pytest.raises(AIServiceUnavailable):
            segmenter.split(PAGES)
    result = segmenter.split(PAGES)

    assert len(gemini.requests) == 3
    assert len(result.concepts) == 2


def test_the_cache_drops_its_oldest_answer_when_full():
    cache = AnswerCache(max_entries=2)

    cache.put("a", "answer a")
    cache.put("b", "answer b")
    cache.put("c", "answer c")

    assert cache.get("a") is None
    assert cache.get("b") == "answer b"
    assert cache.get("c") == "answer c"


# ---------------------------------------------------------------- only concepts that explain (DEC-034)

ICEBREAKER_PAGES = [
    "Opening Challenge\nWhat happens if the university database disappears tomorrow?",  # 1-2
    "A primary key identifies each row.\nNo two rows share a primary key.",  # lines 3-4
]


def icebreaker_answer(explains):
    """Gemini labelled the opening challenge a concept, but says whether it explains anything."""
    return SegmentAnswer.model_validate(
        {
            "suggested_title": "Databases",
            "sections": [
                {"start_line": 1, "first_words": "Opening Challenge", "concept": "Introduction"},
                {"start_line": 3, "first_words": "A primary key identifies", "concept": "Keys"},
            ],
            "key_terms": [
                {"concept": "Introduction", "key_terms": ["database"], "explains_something": explains},
                {"concept": "Keys", "key_terms": ["primary key"], "explains_something": True},
            ],
        }
    )


def test_a_concept_that_explains_nothing_becomes_a_skipped_part():
    segmenter, _ = make_segmenter(icebreaker_answer(explains=False))

    result = segmenter.split(ICEBREAKER_PAGES)

    assert [concept.title for concept in result.concepts] == ["Keys"]
    assert result.skipped[0].content.startswith("Opening Challenge")


def test_a_concept_that_explains_something_is_kept():
    segmenter, _ = make_segmenter(icebreaker_answer(explains=True))

    result = segmenter.split(ICEBREAKER_PAGES)

    assert [concept.title for concept in result.concepts] == ["Introduction", "Keys"]


def test_notes_with_nothing_to_teach_are_refused_without_the_offline_split():
    answer = SegmentAnswer.model_validate(
        {
            "suggested_title": "Databases",
            "sections": [
                {"start_line": 1, "first_words": "Opening Challenge", "concept": "skip"},
                {"start_line": 3, "first_words": "A primary key identifies", "concept": "Keys"},
            ],
            "key_terms": [
                {"concept": "Keys", "key_terms": ["primary key"], "explains_something": False},
            ],
        }
    )
    segmenter, _ = make_segmenter(answer)

    with pytest.raises(NothingToTeach) as refused:
        segmenter.split(ICEBREAKER_PAGES)

    assert refused.value.error_code == "NOTHING_TO_TEACH"
    assert "don't explain them" in refused.value.message


def test_the_prompt_says_what_a_concept_is_and_what_to_skip():
    segmenter, gemini = make_segmenter(GOOD_ANSWER)

    segmenter.split(PAGES)

    instructions = gemini.requests[0]["instructions"]
    assert "A concept must explain something" in instructions
    for part in ("icebreakers and opening challenges", "discussion or reflection questions",
                 "agendas", "quizzes and review questions"):
        assert part in instructions
    assert "explains_something" in instructions
    assert "A heading belongs to the section it introduces" in instructions
    assert "3 to 6 key terms that name the core ideas it teaches" in instructions



def test_topics_are_asked_for_as_short_phrases_that_name_ideas():
    from bybe.ai.gemini_segmenter import INSTRUCTIONS

    # DEC-039: "independent state" rather than a single general word such as "type"
    assert "prefer a short phrase that names the idea" in INSTRUCTIONS
