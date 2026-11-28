"""Tests for seatwork questions: checked, stored once, and rotated (DEC-028, step 4.5)."""

from types import SimpleNamespace

import pytest

from bybe.ai.exceptions import AIServiceUnavailable
from bybe.ai.gemini_seatwork import Question, QuestionsAnswer
from bybe.lessons.seatwork import (
    checked_questions,
    ensure_seatwork_questions,
    pick_questions,
    share_questions,
)

NOTES = (
    "Stacks\n"
    "A stack is a collection where the last item added is the first one removed.\n"
    "Push adds an item to the top of the stack.\n"
    "Pop removes the item at the top of the stack.\n"
    "Peek looks at the top item without removing it.\n"
    "Stacks are used for undo features."
)

GOOD_QUESTIONS = [
    Question(
        question="What is a stack?",
        answer_quote="the last item added is the first one removed",
        kind="main_idea",
    ),
    Question(
        question="What does push do?",
        answer_quote="Push adds an item to the top of the stack.",
        kind="key_term",
    ),
    Question(
        question="What does pop do?",
        answer_quote="Pop removes the item at the top of the stack.",
        kind="key_term",
    ),
    Question(
        question="What does peek do?",
        answer_quote="Peek looks at the top item without removing it.",
        kind="key_term",
    ),
    Question(
        question="What are stacks used for?",
        answer_quote="Stacks are used for undo features.",
        kind="main_idea",
    ),
]

INVENTED = Question(
    question="What is a queue?",
    answer_quote="A queue removes the oldest item first.",  # not in the notes
    kind="key_term",
)


class FakeQuestionWriter:
    """Stands in for GeminiQuestionWriter: gives fixed questions, or raises an error."""

    def __init__(self, questions=None, error=None):
        self.questions = questions
        self.error = error
        self.calls = []

    def write(self, concept_title, concept_text):
        self.calls.append((concept_title, concept_text))
        if self.error:
            raise self.error
        return QuestionsAnswer(questions=self.questions)


def make_concept(seatwork_questions=None):
    return SimpleNamespace(
        id=7, title="Stacks", content=NOTES, seatwork_questions=seatwork_questions
    )


# ---------------------------------------------------------------- checking questions


def test_keeps_only_questions_whose_passage_is_in_the_notes():
    answer = QuestionsAnswer(questions=[GOOD_QUESTIONS[1], INVENTED, GOOD_QUESTIONS[2]])

    kept = checked_questions(answer, NOTES)

    assert kept == [
        {
            "question": "What does push do?",
            "answer_quote": "Push adds an item to the top of the stack.",
            "kind": "key_term",
        },
        {
            "question": "What does pop do?",
            "answer_quote": "Pop removes the item at the top of the stack.",
            "kind": "key_term",
        },
    ]


def test_drops_empty_questions_and_trims_the_rest():
    padded = Question(
        question="  What does push do?  ",
        answer_quote="  Push adds an item to the top of the stack.  ",
        kind="key_term",
    )
    empty = Question(
        question="   ", answer_quote="Stacks are used for undo features.", kind="key_term"
    )

    kept = checked_questions(QuestionsAnswer(questions=[padded, empty]), NOTES)

    assert [question["question"] for question in kept] == ["What does push do?"]
    assert kept[0]["answer_quote"] == "Push adds an item to the top of the stack."


def test_keeps_at_most_five_questions():
    answer = QuestionsAnswer(questions=GOOD_QUESTIONS + GOOD_QUESTIONS[:2])

    assert len(checked_questions(answer, NOTES)) == 5


# ---------------------------------------------------------------- storing questions once


def test_uses_stored_questions_without_asking_gemini():
    stored = [{"question": "Q?", "answer_quote": "Push adds an item", "kind": "key_term"}] * 3
    writer = FakeQuestionWriter(GOOD_QUESTIONS)

    assert ensure_seatwork_questions(make_concept(stored), writer) == stored
    assert writer.calls == []


def test_writes_and_attaches_questions_the_first_time():
    concept = make_concept()
    writer = FakeQuestionWriter(GOOD_QUESTIONS)

    questions = ensure_seatwork_questions(concept, writer)

    assert writer.calls == [("Stacks", NOTES)]
    assert len(questions) == 5
    assert concept.seatwork_questions == questions


def test_too_few_usable_questions_are_never_stored():
    concept = make_concept()
    writer = FakeQuestionWriter([GOOD_QUESTIONS[0], GOOD_QUESTIONS[1], INVENTED, INVENTED])

    with pytest.raises(AIServiceUnavailable):
        ensure_seatwork_questions(concept, writer)

    assert concept.seatwork_questions is None


def test_gemini_being_unavailable_is_passed_on():
    concept = make_concept()
    writer = FakeQuestionWriter(error=AIServiceUnavailable("Every model was busy."))

    with pytest.raises(AIServiceUnavailable):
        ensure_seatwork_questions(concept, writer)

    assert concept.seatwork_questions is None


# ---------------------------------------------------------------- rotation


@pytest.mark.parametrize(
    "times_graded_before, expected",
    [(0, ["1", "2", "3"]), (1, ["4", "5", "1"]), (2, ["2", "3", "4"]), (5, ["1", "2", "3"])],
)
def test_picks_three_questions_starting_further_along_each_time(times_graded_before, expected):
    questions = ["1", "2", "3", "4", "5"]

    assert pick_questions(questions, times_graded_before) == expected


def test_picks_all_questions_every_time_when_there_are_only_three():
    assert pick_questions(["a", "b", "c"], times_graded_before=4) == ["a", "b", "c"]


# ---------------------------------------------------------------- questions about Lino's mistakes

STORED = [
    {"question": f"Question {n}?", "answer_quote": quote, "kind": "key_term"}
    for n, quote in enumerate(
        [
            "the last item added is the first one removed",
            "Push adds an item to the top of the stack.",
            "Pop removes the item at the top of the stack.",
            "Peek looks at the top item without removing it.",
            "Stacks are used for undo features.",
        ],
        start=1,
    )
]


def numbers(picked):
    return [question["question"] for question in picked]


def test_a_question_about_a_wrong_idea_comes_first():
    picked = pick_questions(STORED, 0, ["Peek looks at the top item without removing it."])

    assert numbers(picked) == ["Question 4?", "Question 1?", "Question 2?"]


@pytest.mark.parametrize(
    "passage",
    [
        "Pop removes the item at the top",  # part of the question's answer
        "Stacks\nPop removes the item at the top of the stack. More text.",  # contains it
        "pop: REMOVES the item at the top of the stack",  # case and punctuation differ
    ],
)
def test_matches_wrong_idea_passages_that_overlap_the_answer(passage):
    assert numbers(pick_questions(STORED, 0, [passage]))[0] == "Question 3?"


def test_without_matching_wrong_ideas_the_rotation_is_unchanged():
    assert pick_questions(STORED, 1, ["Queues remove the oldest item."]) == pick_questions(
        STORED, 1
    )


def test_several_mistakes_come_first_in_rotation_order_and_are_capped():
    mistakes = [question["answer_quote"] for question in STORED]  # Lino got everything wrong

    assert numbers(pick_questions(STORED, 1, mistakes)) == [
        "Question 4?",
        "Question 5?",
        "Question 1?",
    ]


# ---------------------------------------------------------------- sharing 6 questions (step 5.4a)


def concepts_of(*sizes, words=10):
    """(concept, stored questions) pairs; sizes are how many questions each concept has stored."""
    return [
        (SimpleNamespace(id=n, content="word " * (words + n)), ["q"] * size)
        for n, size in enumerate(sizes, start=1)
    ]


@pytest.mark.parametrize(
    "count, expected",
    [
        (1, [3]),
        (2, [3, 3]),
        (3, [2, 2, 2]),
        (4, [2, 2, 1, 1]),
        (5, [2, 1, 1, 1, 1]),
        (6, [1, 1, 1, 1, 1, 1]),
    ],
)
def test_six_questions_are_shared_between_the_concepts(count, expected):
    concepts = concepts_of(*[5] * count)

    counts = share_questions(concepts, has_wrong_idea=set())

    assert sorted(counts.values(), reverse=True) == expected
    assert sum(counts.values()) <= 6


def test_bigger_concepts_get_the_extra_questions():
    concepts = concepts_of(3, 5, 4, 5)  # concept 4 has the most questions and the longest notes

    assert share_questions(concepts, has_wrong_idea=set()) == {1: 1, 2: 2, 3: 1, 4: 2}


def test_a_wrong_idea_gets_its_mistake_question_plus_one_more():
    concepts = concepts_of(5, 5, 5, 5, 5)

    counts = share_questions(concepts, has_wrong_idea={1})

    assert counts[1] == 2
    assert sum(counts.values()) == 6


def test_a_concept_never_gets_more_questions_than_it_has():
    assert share_questions(concepts_of(3, 3), has_wrong_idea=set()) == {1: 3, 2: 3}
    assert share_questions(concepts_of(3), has_wrong_idea={1}) == {1: 3}


def test_picking_a_given_number_of_questions():
    assert pick_questions(["a", "b", "c", "d", "e"], 0, count=1) == ["a"]
