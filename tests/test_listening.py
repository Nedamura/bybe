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
        "topics": [],
        "lino_reaction": "Oh, like plates in the cafeteria! Which plate comes off first?",
        "lino_got_it_reaction": "Ohhh, so the newest plate comes off first. I get it!",
    }
    fields.update(changes)
    return ListenAnswer(**fields)


class FakeListener:
    """Stands in for GeminiListener: gives a fixed answer, or raises an error."""

    def __init__(self, answer=None, error=None):
        self.answer = answer
        self.error = error
        self.calls = []

    def listen(
        self, concept_title, concept_text, explanation, earlier_turns=(), last=False, topics=()
    ):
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
            "topics": {},  # the concept has no topics (key terms)
            "lino_gets_it": False,  # a missing point is left
        },
        simplicity=0.8,
    )


def test_sends_the_concept_and_the_explanation():
    listener = FakeListener(answer())

    listen_to_explanation(listener, CONCEPT, EXPLANATION)

    assert listener.calls == [("Stacks", NOTES, EXPLANATION)]


def test_trims_the_reaction():
    reply = answer(lino_reaction="  Oh, plates!  \n", missing_points=["Push adds an item"])

    assert heard(reply).reaction == "Oh, plates!"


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
        kind="false",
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
            kind="false",
        ),
        WrongIdea(
            student_quote="Pop removes items from the middle",  # the student never said this
            notes_quote="removes the item at the top of the stack.",
            kind="false",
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


# ---------------------------------------------------------------- the topic guide (DEC-035)


def topic(name, state):
    from bybe.ai.gemini_listener import TopicState

    return TopicState(topic=name, state=state)


def test_the_topic_guide_lists_the_concepts_topics_in_three_states():
    concept = SimpleNamespace(title="Stacks", content=NOTES, key_terms=["push", "pop", "LIFO"])
    listener = FakeListener(answer(topics=[topic("Push", "explained"), topic("pop", "mentioned")]))

    result = listen_to_explanation(listener, concept, EXPLANATION)

    assert result.needs["topics"] == {"push": "explained", "pop": "mentioned", "LIFO": "not_yet"}


def test_the_topic_guide_ignores_topics_the_concept_does_not_have():
    concept = SimpleNamespace(title="Stacks", content=NOTES, key_terms=["push"])
    listener = FakeListener(answer(topics=[topic("queue", "explained"), topic("push", "mentioned")]))

    result = listen_to_explanation(listener, concept, EXPLANATION)

    assert result.needs["topics"] == {"push": "mentioned"}


def test_a_topic_never_goes_back_within_a_session():
    concept = SimpleNamespace(title="Stacks", content=NOTES, key_terms=["push", "pop"])
    listener = FakeListener(answer(topics=[topic("push", "mentioned"), topic("pop", "not_yet")]))

    result = listen_to_explanation(
        listener, concept, EXPLANATION, earlier_topics={"push": "explained", "pop": "mentioned"}
    )

    assert result.needs["topics"] == {"push": "explained", "pop": "mentioned"}


def test_an_incomplete_or_extra_answer_is_never_a_wrong_idea():
    # The router case (DEC-035): a shorter list with an extra item, both quotes real
    idea = WrongIdea(
        student_quote="pop takes the BOTTOM plate   out first",
        notes_quote="Pop: removes the item at the top of the stack.",
        kind="incomplete_or_extra",
    )

    needs = heard(answer(wrong_ideas=[idea])).needs

    assert needs["wrong_ideas"] == []
    assert needs["unsure_ideas"] == []


def test_a_topic_explained_wrongly_is_only_mentioned():
    concept = SimpleNamespace(title="Stacks", content=NOTES, key_terms=["pop", "push"])
    wrong = WrongIdea(
        student_quote="pop takes the BOTTOM plate   out first",
        notes_quote="Pop: removes the item at the top of the stack.",
        kind="false",
    )
    listener = FakeListener(
        answer(wrong_ideas=[wrong], topics=[topic("pop", "explained"), topic("push", "explained")])
    )

    result = listen_to_explanation(listener, concept, EXPLANATION)

    assert result.needs["topics"] == {"pop": "mentioned", "push": "explained"}


def test_a_lone_word_is_never_a_wrong_idea():
    concept = SimpleNamespace(title="Stacks", content=NOTES, key_terms=[])
    lone = WrongIdea(student_quote="pop", notes_quote="Pop: removes the item at the top of the stack.", kind="false")

    result = listen_to_explanation(FakeListener(answer(wrong_ideas=[lone])), concept, EXPLANATION)

    assert result.needs["wrong_ideas"] == []
    assert result.needs["unsure_ideas"] == [lone.model_dump(exclude={"kind"})]


def test_a_list_compared_with_a_list_is_never_a_wrong_idea():
    notes = "A home wireless router combines routing, switching, wireless access, DHCP, and NAT."
    concept = SimpleNamespace(title="Routers", content=notes, key_terms=[])
    lists = WrongIdea(
        student_quote="DHCP, DNS, and more",
        notes_quote="routing, switching, wireless access, DHCP, and NAT",
        kind="false",
    )
    explanation = "It combines services such as DHCP, DNS, and more"

    result = listen_to_explanation(FakeListener(answer(wrong_ideas=[lists])), concept, explanation)

    assert result.needs["wrong_ideas"] == []
    assert result.needs["unsure_ideas"] == [lists.model_dump(exclude={"kind"})]


def test_is_a_list():
    from bybe.lessons.listening import is_a_list

    assert is_a_list("DHCP, DNS, and more")
    assert is_a_list("routing, switching, wireless access, DHCP, and NAT.")
    assert not is_a_list("you take the plate from the bottom of the pile first")
    assert not is_a_list("Pop removes the item at the top of the stack.")
    assert not is_a_list("You push a plate onto the top, and when you pop, you take the bottom one")
    assert not is_a_list("Random order, then sorted")  # "and" and "or" only as whole words


# ---------------------------------------------------------------- Lino gets it (DEC-035 amendment)

TOPICS_CONCEPT = SimpleNamespace(title="Stacks", content=NOTES, key_terms=["push", "pop"])


def test_lino_gets_it_when_every_topic_is_explained():
    reply = answer(topics=[topic("push", "explained"), topic("pop", "explained")],
                   missing_points=["Peek looks at the top item"])

    result = listen_to_explanation(FakeListener(reply), TOPICS_CONCEPT, EXPLANATION)

    assert result.needs["lino_gets_it"] is True
    assert result.reaction == "Ohhh, so the newest plate comes off first. I get it!"


def test_lino_gets_it_counts_topics_explained_in_earlier_messages():
    reply = answer(topics=[topic("pop", "explained")])

    result = listen_to_explanation(
        FakeListener(reply), TOPICS_CONCEPT, EXPLANATION, earlier_topics={"push": "explained"}
    )

    assert result.needs["lino_gets_it"] is True


@pytest.mark.parametrize("states", [["explained", "mentioned"], ["explained"]],
                         ids=["one-only-mentioned", "one-not-yet"])
def test_lino_does_not_get_it_while_a_topic_is_not_explained(states):
    reply = answer(topics=[topic(name, state) for name, state in zip(["push", "pop"], states)])

    result = listen_to_explanation(FakeListener(reply), TOPICS_CONCEPT, EXPLANATION)

    assert result.needs["lino_gets_it"] is False
    assert result.reaction == "Oh, like plates in the cafeteria! Which plate comes off first?"


def test_lino_does_not_get_it_with_a_wrong_idea():
    wrong = WrongIdea(student_quote="Pop takes the bottom plate out first",
                      notes_quote="removes the item at the top of the stack", kind="false")
    reply = answer(wrong_ideas=[wrong], topics=[topic("push", "explained")])
    concept = SimpleNamespace(title="Stacks", content=NOTES, key_terms=["push"])

    result = listen_to_explanation(FakeListener(reply), concept, EXPLANATION)

    assert result.needs["wrong_ideas"]
    assert result.needs["lino_gets_it"] is False


def test_without_topics_lino_gets_it_when_nothing_is_missing():
    assert heard(answer()).needs["lino_gets_it"] is True
    assert heard(answer(missing_points=["Push adds an item"])).needs["lino_gets_it"] is False


@pytest.mark.parametrize("got_it", ["Ohhh, so the top plate goes first? I get it!", "   "],
                         ids=["asks-a-question", "empty"])
def test_a_fixed_line_replaces_a_got_it_reply_that_asks_or_is_empty(got_it):
    from bybe.lessons.listening import GOT_IT_LINE

    assert heard(answer(lino_got_it_reaction=got_it)).reaction == GOT_IT_LINE
