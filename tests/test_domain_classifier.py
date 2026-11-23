from collections import Counter

import pytest

from bybe.ai.exceptions import AIServiceUnavailable
from bybe.importing.cs_it_terms import CS_IT_TERMS
from bybe.importing.domain_classifier import (
    DomainResult,
    FallbackDomainClassifier,
    KeywordDomainClassifier,
    check_domain,
    find_cs_it_terms,
    normalize_for_matching,
)
from bybe.importing.exceptions import OffTopicMaterialException

FILLER = " word" * 200


@pytest.fixture
def classifier():
    return KeywordDomainClassifier(min_distinct_terms=3, min_term_share=0.02)


def test_accepts_cs_text(classifier):
    text = (
        "Python supports object-oriented programming. A child class gets methods "
        "from its base class through inheritance, and a for loop repeats a block of code."
    )

    result = classifier.classify(text)

    assert result.is_cs_it is True
    assert "6 different" in result.reason
    assert result.checked_by == "keyword"


def test_rejects_off_topic_text(classifier):
    text = (
        "Knead the dough for ten minutes, let it rise for an hour, "
        "then bake the loaf until the crust is golden."
    )

    assert classifier.classify(text).is_cs_it is False


def test_ignores_everyday_words(classifier):
    text = (
        "The class sat at a long table. Each object in the room had a function, "
        "and the network of friends kept a memory of the loop trail."
    )

    assert find_cs_it_terms(text) == Counter()
    assert classifier.classify(text).is_cs_it is False


def test_accepts_few_terms_when_they_are_a_large_share(classifier):
    result = classifier.classify("We use SQL to ask a database for data.")

    assert result.is_cs_it is True


def test_accepts_enough_different_terms_in_long_text(classifier):
    result = classifier.classify("Python, Java and SQL are popular." + FILLER)

    assert result.is_cs_it is True


def test_rejects_too_few_terms_in_long_text(classifier):
    result = classifier.classify("Python and Java are popular." + FILLER)

    assert result.is_cs_it is False


def test_empty_text_is_not_cs_it(classifier):
    assert classifier.classify("").is_cs_it is False


def test_finds_plurals_hyphens_and_any_case():
    found = find_cs_it_terms("Linked lists, Object-Oriented code, and POINTERS")

    assert found == Counter({"linked list": 1, "object oriented": 1, "pointer": 1})


def test_matches_whole_words_only():
    assert find_cs_it_terms("A digit in a capillary near the Javanese coast") == Counter()


def test_finds_terms_with_symbols():
    found = find_cs_it_terms("C++ and C# files use #include")

    assert found == Counter({"c++": 1, "c#": 1, "#include": 1})


def test_dictionary_terms_are_written_for_matching():
    assert len(set(CS_IT_TERMS)) == len(CS_IT_TERMS)
    for term in CS_IT_TERMS:
        assert term == normalize_for_matching(term)


class FakeClassifier:
    """Stands in for a real classifier: gives a fixed result, or raises an error."""

    def __init__(self, result=None, error=None):
        self.result = result
        self.error = error
        self.texts = []

    def classify(self, text):
        self.texts.append(text)
        if self.error:
            raise self.error
        return self.result


GEMINI_YES = DomainResult(is_cs_it=True, reason="It explains SQL joins.", checked_by="gemini")
KEYWORD_NO = DomainResult(is_cs_it=False, reason="No CS/IT terms.", checked_by="keyword")


def test_fallback_uses_gemini_when_it_answers():
    backup = FakeClassifier(result=KEYWORD_NO)
    classifier = FallbackDomainClassifier(main=FakeClassifier(result=GEMINI_YES), backup=backup)

    assert classifier.classify("Some material.") == GEMINI_YES
    assert backup.texts == []


def test_fallback_uses_keywords_when_gemini_is_unavailable():
    main = FakeClassifier(error=AIServiceUnavailable("Gemini request failed."))
    backup = FakeClassifier(result=KEYWORD_NO)
    classifier = FallbackDomainClassifier(main=main, backup=backup)

    assert classifier.classify("Some material.") == KEYWORD_NO
    assert backup.texts == ["Some material."]


def test_fallback_does_not_hide_other_errors():
    main = FakeClassifier(error=ValueError("a bug"))
    classifier = FallbackDomainClassifier(main=main, backup=FakeClassifier(result=KEYWORD_NO))

    with pytest.raises(ValueError):
        classifier.classify("Some material.")


def test_check_domain_returns_result_for_cs_material():
    assert check_domain(FakeClassifier(result=GEMINI_YES), "Some material.") == GEMINI_YES


def test_check_domain_rejects_off_topic_material():
    with pytest.raises(OffTopicMaterialException) as caught:
        check_domain(FakeClassifier(result=KEYWORD_NO), "Some material.")

    assert caught.value.error_code == "OFF_TOPIC"
    assert "computer science or IT" in caught.value.message
