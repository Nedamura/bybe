"""Tests for Lino listening: rejections and code checks on Gemini's answer (DEC-028, step 4.4)."""

from types import SimpleNamespace

import pytest

from bybe.ai.exceptions import AIServiceUnavailable
from bybe.ai.gemini_listener import ListenAnswer, WrongIdea
from bybe.lessons.exceptions import ExplanationRejected
from bybe.lessons.listening import LinoHeard, listen_to_explanation
from bybe.lessons.quotes import quote_found

NOTES = (
    "Stacks\n"
    "A stack is a collection where the last item added is the first one removed.\n"
    "Push adds an item to the top of the stack.\n"
    "Pop\n"
    "removes the item at the top of the stack.\n"
    "A table has one PK."
)

CONCEPT = SimpleNamespace(title="Stacks", content=NOTES)

EXPLANATION = (
    "A stack is like a pile of plates in the cafeteria. You put new plates on top. "
    "Pop takes the bottom plate out first, which is why we call it LIFO. "
    "Every table has a PK too."
)


def answer(**changes):
    """A ListenAnswer that passes every check, with some fields changed."""
    fields = {
        "in_english": True,
        "on_topic": True,
        "wrong_ideas": [],
        "missing_points": [],
        "unexplained_terms": [],
        "simplicity": 0.8,
        "lino_reaction": "Oh, like plates in the cafeteria! Which plate comes off first?",
    }
    fields.update(changes)
    return ListenAnswer(**fields)


class FakeListener:
    """Stands in for GeminiListener: gives a fixed answer, or raises an error."""

    def __init__(self, answer=None, error=None):
        self.answer = answer
        self.error = error
        self.calls = []

    def listen(self, concept_title, concept_text, explanation, earlier_turns=(), last=False):
        self.calls.append((concept_title, concept_text, explanation))
        if self.error:
            raise self.error
        return self.answer


def heard(listen_answer, explanation=EXPLANATION):
    return listen_to_explanation(FakeListener(listen_answer), CONCEPT, explanation)


def rejection(listen_answer):
    with pytest.raises(ExplanationRejected) as error:
        heard(listen_answer)
    return error.value


# ---------------------------------------------------------------- what Lino heard


def test_returns_lino_reaction_needs_and_simplicity():
    result = heard(answer(missing_points=["Push adds an item to the top"]))

    assert result == LinoHeard(
        reaction="Oh, like plates in the cafeteria! Which plate comes off first?",
        needs={
            "wrong_ideas": [],
            "unsure_ideas": [],
            "missing_points": ["Push adds an item to the top"],
            "unexplained_terms": [],
        },
        simplicity=0.8,
    )


def test_sends_the_concept_and_the_explanation():
    listener = FakeListener(answer())

    listen_to_explanation(listener, CONCEPT, EXPLANATION)

    assert listener.calls == [("Stacks", NOTES, EXPLANATION)]


def test_trims_the_reaction():
    assert heard(answer(lino_reaction="  Oh, plates!  \n")).reaction == "Oh, plates!"


# ---------------------------------------------------------------- rejections


def test_rejects_an_explanation_that_is_not_in_english():
    error = rejection(answer(in_english=False, on_topic=False))

    assert error.error_code == "NOT_ENGLISH"  # checked before "on topic"
    assert error.message == "Please explain it in English."


def test_rejects_an_off_topic_explanation_naming_the_concept():
    error = rejection(answer(on_topic=False))

    assert error.error_code == "OFF_TOPIC"
    assert '"Stacks"' in error.message


# ---------------------------------------------------------------- wrong ideas


def test_keeps_a_wrong_idea_when_both_quotes_are_found():
    idea = WrongIdea(
        # different case, spacing, and an added colon, as Gemini sometimes writes them
        student_quote="pop takes the BOTTOM plate   out first",
        notes_quote="Pop: removes the item at the top of the stack.",
    )

    needs = heard(answer(wrong_ideas=[idea])).needs

    assert needs["wrong_ideas"] == [
        {
            "student_quote": "pop takes the BOTTOM plate   out first",
            "notes_quote": "Pop: removes the item at the top of the stack.",
        }
    ]
    assert needs["unsure_ideas"] == []


@pytest.mark.parametrize(
    "idea",
    [
        WrongIdea(
            student_quote="Pop takes the bottom plate out first",
            notes_quote="Pop always removes the oldest item.",  # not in the notes
        ),
        WrongIdea(
            student_quote="Pop removes items from the middle",  # the student never said this
            notes_quote="removes the item at the top of the stack.",
        ),
    ],
    ids=["notes-quote-not-found", "student-quote-not-found"],
)
def test_a_wrong_idea_without_both_quotes_is_only_unsure(idea):
    needs = heard(answer(wrong_ideas=[idea])).needs

    assert needs["wrong_ideas"] == []
    assert needs["unsure_ideas"] == [
        {"student_quote": idea.student_quote, "notes_quote": idea.notes_quote}
    ]


# ---------------------------------------------------------------- other needs


def test_keeps_only_unexplained_terms_that_are_in_the_explanation():
    terms = ["LIFO", "FIFO", "lifo", " PK ", ""]

    needs = heard(answer(unexplained_terms=terms)).needs

    # FIFO was never written; "lifo" repeats LIFO; "PK" is short but real
    assert needs["unexplained_terms"] == ["LIFO", "PK"]


def test_caps_the_lists():
    explanation = f"{EXPLANATION} alpha beta gamma delta epsilon zeta"
    terms = ["alpha", "beta", "gamma", "delta", "epsilon", "zeta"]
    points = ["one", "two", "  ", "three", "four", "five"]

    needs = heard(answer(unexplained_terms=terms, missing_points=points), explanation).needs

    assert needs["unexplained_terms"] == ["alpha", "beta", "gamma", "delta", "epsilon"]
    assert needs["missing_points"] == ["one", "two", "three", "four"]


@pytest.mark.parametrize("given, kept", [(1.7, 1.0), (-0.2, 0.0), (0.45, 0.45)])
def test_limits_simplicity_to_between_0_and_1(given, kept):
    assert heard(answer(simplicity=given)).simplicity == kept


# ---------------------------------------------------------------- Gemini problems


def test_an_empty_reaction_means_gemini_gave_no_usable_answer():
    with pytest.raises(AIServiceUnavailable):
        heard(answer(lino_reaction="   "))


def test_gemini_being_unavailable_is_passed_on():
    listener = FakeListener(error=AIServiceUnavailable("Every model was busy."))

    with pytest.raises(AIServiceUnavailable):
        listen_to_explanation(listener, CONCEPT, EXPLANATION)


# ---------------------------------------------------------------- quote matching


@pytest.mark.parametrize(
    "quote",
    [
        "Push adds an item to the top of the stack.",
        "push ADDS an item",
        "Pop: removes the item",  # a colon Gemini added, across a line break
        "“Pop” removes the item",  # curly quotes
        "PK",
    ],
)
def test_quote_found_ignores_case_spaces_and_punctuation(quote):
    assert quote_found(quote, NOTES)


@pytest.mark.parametrize("quote", ["Pop removes the oldest item", "Q", "", "  ...  "])
def test_quote_not_found(quote):
    assert not quote_found(quote, NOTES)
