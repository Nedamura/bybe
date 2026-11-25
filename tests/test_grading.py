"""Tests for grading Lino's seatwork: one request, and code checks on every verdict (step 4.5)."""

from types import SimpleNamespace

import pytest

from bybe.ai.exceptions import AIServiceUnavailable
from bybe.ai.gemini_seatwork import GradeAnswer, Question, QuestionsAnswer, Verdict
from bybe.lessons.grading import NOT_TAUGHT_ANSWER, UNSURE_ANSWER, grade_session

STACK_NOTES = (
    "A stack is a collection where the last item added is the first one removed.\n"
    "Push adds an item to the top of the stack.\n"
    "Pop removes the item at the top of the stack.\n"
    "Peek looks at the top item without removing it.\n"
    "Stacks are used for undo features."
)

STACK_QUESTIONS = [
    {
        "question": "What is a stack?",
        "answer_quote": "the last item added is the first one removed",
        "kind": "main_idea",
    },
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
    {
        "question": "What does peek do?",
        "answer_quote": "Peek looks at the top item without removing it.",
        "kind": "key_term",
    },
    {
        "question": "What are stacks used for?",
        "answer_quote": "Stacks are used for undo features.",
        "kind": "main_idea",
    },
]

QUEUE_NOTES = "A queue removes the oldest item first.\nEnqueue adds an item to the back."

QUEUE_QUESTIONS = [
    {
        "question": "Which item leaves a queue first?",
        "answer_quote": "A queue removes the oldest item first.",
        "kind": "main_idea",
    },
    {
        "question": "What does enqueue do?",
        "answer_quote": "Enqueue adds an item to the back.",
        "kind": "key_term",
    },
    {
        "question": "What is a queue?",
        "answer_quote": "A queue removes the oldest item first.",
        "kind": "main_idea",
    },
]

PLATES = (
    "A stack is like a pile of plates: the last plate you put on is the first one you take off. "
    "Push puts a plate on top."
)


def concept(id, title, notes, questions):
    return SimpleNamespace(id=id, title=title, content=notes, seatwork_questions=questions)


def lesson(concept, explanation, wrong_ideas=(), simplicity=0.8):
    needs = {
        "wrong_ideas": list(wrong_ideas),
        "unsure_ideas": [],
        "missing_points": [],
        "unexplained_terms": [],
    }
    return SimpleNamespace(
        concept=concept, explanation=explanation, needs=needs, simplicity=simplicity
    )


def verdict(question_id, result, quote="", answer="An answer."):
    return Verdict(question_id=question_id, verdict=result, student_quote=quote, lino_answer=answer)


class FakeGrader:
    """Stands in for GeminiGrader: gives a fixed answer or raises an error; records requests."""

    def __init__(self, verdicts=(), summary="I learned about plates!", error=None):
        self.answer = GradeAnswer(verdicts=list(verdicts), lino_summary=summary)
        self.error = error
        self.requests = []

    def grade(self, concepts):
        self.requests.append(concepts)
        if self.error:
            raise self.error
        return self.answer


class FakeQuestionWriter:
    def __init__(self, questions):
        self.questions = questions
        self.calls = []

    def write(self, concept_title, concept_text):
        self.calls.append(concept_title)
        return QuestionsAnswer(questions=self.questions)


NO_WRITER = FakeQuestionWriter(questions=[])  # every concept in these tests already has questions


def never_graded(concept):
    return 0


def grade(attempts, grader, times_graded_before=never_graded, writer=NO_WRITER):
    return grade_session(attempts, writer, grader, times_graded_before)


@pytest.fixture
def stacks():
    return concept(1, "Stacks", STACK_NOTES, STACK_QUESTIONS)


# ---------------------------------------------------------------- what the grader is sent


def test_sends_one_request_with_the_concept_its_explanations_and_three_questions(stacks):
    grader = FakeGrader(
        [verdict("q1", "not_taught"), verdict("q2", "not_taught"), verdict("q3", "not_taught")]
    )

    grade([lesson(stacks, PLATES)], grader)

    assert len(grader.requests) == 1
    (sent,) = grader.requests[0]
    assert sent.title == "Stacks"
    assert sent.text == STACK_NOTES
    assert sent.explanations == [PLATES]
    assert sent.questions == [
        ("q1", "What is a stack?", "the last item added is the first one removed"),
        ("q2", "What does push do?", "Push adds an item to the top of the stack."),
        ("q3", "What does pop do?", "Pop removes the item at the top of the stack."),
    ]


def test_asks_different_questions_when_the_concept_was_graded_before(stacks):
    grader = FakeGrader([verdict(f"q{n}", "not_taught") for n in (1, 2, 3)])

    grade([lesson(stacks, PLATES)], grader, times_graded_before=lambda concept: 1)

    asked = [question for _, question, _ in grader.requests[0][0].questions]
    assert asked == ["What does peek do?", "What are stacks used for?", "What is a stack?"]


def test_two_lessons_on_one_concept_are_graded_together(stacks):
    follow_up = "Pop takes the top plate off the pile."
    grader = FakeGrader(
        [
            verdict("q1", "correct", "the last plate you put on is the first one you take off"),
            verdict("q2", "correct", "Push puts a plate on top"),
            verdict("q3", "correct", "Pop takes the top plate off"),  # from the second lesson
        ]
    )

    results = grade([lesson(stacks, PLATES), lesson(stacks, follow_up)], grader)

    assert grader.requests[0][0].explanations == [PLATES, follow_up]
    assert results["score"] == {"correct": 3, "out_of": 3}


def test_every_concept_in_the_session_shares_one_request(stacks):
    queues = concept(2, "Queues", QUEUE_NOTES, QUEUE_QUESTIONS)
    queue_explanation = (
        "A queue is like a line at the canteen. The person who came first leaves first."
    )
    grader = FakeGrader(
        [verdict(f"q{n}", "not_taught") for n in (1, 2, 3)]
        + [
            verdict("q4", "correct", "The person who came first leaves first"),
            verdict("q5", "not_taught"),
            verdict("q6", "correct", "A queue is like a line at the canteen"),
        ]
    )

    results = grade([lesson(stacks, PLATES), lesson(queues, queue_explanation)], grader)

    assert len(grader.requests) == 1
    assert [sent.title for sent in grader.requests[0]] == ["Stacks", "Queues"]
    assert [question_id for question_id, _, _ in grader.requests[0][1].questions] == [
        "q4",
        "q5",
        "q6",
    ]
    assert [(c["title"], c["correct"], c["asked"]) for c in results["concepts"]] == [
        ("Stacks", 0, 3),
        ("Queues", 2, 3),
    ]
    assert results["score"] == {"correct": 2, "out_of": 6}


# ---------------------------------------------------------------- checking verdicts


def test_builds_the_results_for_checked_verdicts(stacks):
    grader = FakeGrader(
        [
            verdict(
                "q1",
                "correct",
                "the last plate you put on is the first one you take off",
                "Last on, first off!",
            ),
            verdict("q2", "correct", "Push puts a plate on top", "Push puts a plate on top!"),
            verdict("q3", "not_taught", "", "Quack, you didn't tell me about pop!"),
        ],
        summary="  I learned that stacks are piles of plates!  ",
    )

    results = grade([lesson(stacks, PLATES, simplicity=0.9)], grader)

    assert results == {
        "concepts": [
            {
                "concept_id": 1,
                "title": "Stacks",
                "correct": 2,
                "asked": 3,
                "out_of": 3,
                "seatwork": [
                    {
                        "question": "What is a stack?",
                        "verdict": "correct",
                        "lino_answer": "Last on, first off!",
                        "student_quote": "the last plate you put on is the first one you take off",
                        "notes_quote": "",
                    },
                    {
                        "question": "What does push do?",
                        "verdict": "correct",
                        "lino_answer": "Push puts a plate on top!",
                        "student_quote": "Push puts a plate on top",
                        "notes_quote": "",
                    },
                    {
                        "question": "What does pop do?",
                        "verdict": "not_taught",
                        "lino_answer": "Quack, you didn't tell me about pop!",
                        "student_quote": "",
                        "notes_quote": "",
                    },
                ],
                "lino_believes": [],
                "simplicity": 0.9,
            }
        ],
        "score": {"correct": 2, "out_of": 3},
        "lino_summary": "I learned that stacks are piles of plates!",
    }


def test_a_correct_answer_without_the_students_words_is_not_taught(stacks):
    grader = FakeGrader(
        [
            verdict(
                "q1", "correct", "A stack is a last in, first out structure", "LIFO!"
            ),  # never said
            verdict("q2", "not_taught"),
            verdict("q3", "not_taught"),
        ]
    )

    item = grade([lesson(stacks, PLATES)], grader)["concepts"][0]["seatwork"][0]

    assert item["verdict"] == "not_taught"
    assert item["lino_answer"] == NOT_TAUGHT_ANSWER  # Gemini's own answer is not trusted
    assert item["student_quote"] == ""


POP_BELIEF = {
    "student_quote": "Pop takes the bottom plate out",
    "notes_quote": "Pop removes the item at the top of the stack.",
}


def test_a_wrong_answer_that_listening_also_found_shows_what_the_notes_say(stacks):
    explanation = f"{PLATES} Pop takes the bottom plate out."
    grader = FakeGrader(
        [
            # the question about the wrong idea is asked first
            verdict("q1", "wrong", "Pop takes the bottom plate out", "Pop takes the bottom plate!"),
            verdict("q2", "not_taught"),
            verdict("q3", "not_taught"),
        ]
    )

    seatwork = grade([lesson(stacks, explanation, [POP_BELIEF])], grader)["concepts"][0]["seatwork"]
    item = seatwork[0]

    assert item == {
        "question": "What does pop do?",
        "verdict": "wrong",
        "lino_answer": "Pop takes the bottom plate!",
        "student_quote": "Pop takes the bottom plate out",
        "notes_quote": "Pop removes the item at the top of the stack.",
    }


def test_a_wrong_answer_that_listening_did_not_find_is_only_unsure(stacks):
    # As in the step 4.6 live run: a correct sentence graded "wrong", with a real student quote
    explanation = f"{PLATES} Pop takes the bottom plate out."
    grader = FakeGrader(
        [
            verdict("q1", "not_taught"),
            verdict("q2", "not_taught"),
            verdict("q3", "wrong", "Pop takes the bottom plate out", "Pop takes the bottom plate!"),
        ]
    )

    item = grade([lesson(stacks, explanation)], grader)["concepts"][0]["seatwork"][2]

    assert item == {
        "question": "What does pop do?",
        "verdict": "unsure",  # two checks must agree before Lino is marked wrong
        "lino_answer": UNSURE_ANSWER,
        "student_quote": "",
        "notes_quote": "",
    }


def test_a_wrong_idea_about_a_different_passage_does_not_confirm_a_wrong_answer(stacks):
    push_belief = {
        "student_quote": "Push puts a plate on top",
        "notes_quote": "Push adds an item to the top of the stack.",
    }
    explanation = f"{PLATES} Pop takes the bottom plate out."
    grader = FakeGrader(
        [
            verdict("q1", "not_taught"),  # push, asked first because of the belief
            verdict("q2", "not_taught"),  # what is a stack
            verdict("q3", "wrong", "Pop takes the bottom plate out"),  # pop
        ]
    )

    seatwork = grade([lesson(stacks, explanation, [push_belief])], grader)["concepts"][0][
        "seatwork"
    ]

    assert [item["question"] for item in seatwork] == [
        "What does push do?",
        "What is a stack?",
        "What does pop do?",
    ]
    assert seatwork[2]["verdict"] == "unsure"  # listening found a mistake about push, not pop


def test_a_wrong_answer_without_the_students_words_is_only_unsure(stacks):
    grader = FakeGrader(
        [
            verdict("q1", "not_taught"),
            verdict("q2", "not_taught"),
            verdict("q3", "wrong", "Pop removes the bottom item", "Pop removes the bottom!"),
        ]
    )

    item = grade([lesson(stacks, PLATES)], grader)["concepts"][0]["seatwork"][2]

    assert item["verdict"] == "unsure"  # never called wrong without proof
    assert item["lino_answer"] == UNSURE_ANSWER
    assert item["student_quote"] == item["notes_quote"] == ""


def test_lino_gets_a_default_answer_when_gemini_gives_none(stacks):
    grader = FakeGrader(
        [
            verdict("q1", "not_taught", answer=""),
            verdict("q2", "correct", "Push puts a plate on top", answer="  "),
            verdict("q3", "not_taught"),
        ],
        summary="",
    )

    results = grade([lesson(stacks, PLATES)], grader)
    seatwork = results["concepts"][0]["seatwork"]

    assert seatwork[0]["lino_answer"] == NOT_TAUGHT_ANSWER
    assert seatwork[1]["lino_answer"] == "Push puts a plate on top"  # the student's own words
    assert results["lino_summary"] == "Thank you for teaching me today!"


def test_a_skipped_question_makes_the_answer_unusable(stacks):
    grader = FakeGrader([verdict("q1", "not_taught"), verdict("q3", "not_taught")])

    with pytest.raises(AIServiceUnavailable):
        grade([lesson(stacks, PLATES)], grader)


def test_unknown_and_repeated_question_ids_are_ignored(stacks):
    grader = FakeGrader(
        [
            verdict("q9", "correct", "Push puts a plate on top"),  # we never asked q9
            verdict(" q1 ", "not_taught"),
            verdict("q1", "correct", "Push puts a plate on top"),  # a second verdict for q1
            verdict("q2", "not_taught"),
            verdict("q3", "not_taught"),
        ]
    )

    results = grade([lesson(stacks, PLATES)], grader)

    assert [item["verdict"] for item in results["concepts"][0]["seatwork"]] == ["not_taught"] * 3


# ---------------------------------------------------------------- Lino's beliefs and notes


def test_lists_what_lino_believes_from_listening_without_repeats(stacks):
    belief = {
        "student_quote": "Pop takes the bottom plate out",
        "notes_quote": "Pop removes the item at the top of the stack.",
    }
    other = {
        "student_quote": "Peek removes the top plate",
        "notes_quote": "Peek looks at the top item",
    }
    grader = FakeGrader([verdict(f"q{n}", "not_taught") for n in (1, 2, 3)])

    results = grade(
        [lesson(stacks, PLATES, [belief]), lesson(stacks, PLATES, [belief, other])], grader
    )

    assert results["concepts"][0]["lino_believes"] == [belief, other]


def test_simplicity_is_the_average_of_the_lessons_or_none(stacks):
    grader = FakeGrader([verdict(f"q{n}", "not_taught") for n in (1, 2, 3)])

    two = grade(
        [lesson(stacks, PLATES, simplicity=0.6), lesson(stacks, PLATES, simplicity=0.9)], grader
    )
    none = grade([lesson(stacks, PLATES, simplicity=None)], grader)

    assert two["concepts"][0]["simplicity"] == 0.75
    assert none["concepts"][0]["simplicity"] is None


# ---------------------------------------------------------------- questions written during grading


def test_writes_questions_for_a_concept_that_has_none_yet():
    new = concept(3, "Stacks", STACK_NOTES, None)
    writer = FakeQuestionWriter([Question(**question) for question in STACK_QUESTIONS])
    grader = FakeGrader([verdict(f"q{n}", "not_taught") for n in (1, 2, 3)])

    grade([lesson(new, PLATES)], grader, writer=writer)

    assert writer.calls == ["Stacks"]
    assert len(new.seatwork_questions) == 5


def test_new_questions_stay_attached_even_if_grading_fails():
    new = concept(3, "Stacks", STACK_NOTES, None)
    writer = FakeQuestionWriter([Question(**question) for question in STACK_QUESTIONS])
    grader = FakeGrader(error=AIServiceUnavailable("Every model was busy."))

    with pytest.raises(AIServiceUnavailable):
        grade([lesson(new, PLATES)], grader, writer=writer)

    assert len(new.seatwork_questions) == 5  # saved by the caller, so they are not written twice


def test_a_question_about_a_wrong_idea_lino_picked_up_is_asked(stacks):
    belief = {
        "student_quote": "Pop takes the bottom plate out",
        "notes_quote": "Pop removes the item at the top of the stack.",
    }
    explanation = f"{PLATES} Pop takes the bottom plate out."
    grader = FakeGrader(
        [
            verdict("q1", "wrong", "Pop takes the bottom plate out", "Pop takes the bottom plate!"),
            verdict("q2", "not_taught"),
            verdict("q3", "not_taught"),
        ]
    )

    # graded once before, so the rotation alone would ask about peek, uses, and "what is a stack"
    results = grade(
        [lesson(stacks, explanation, [belief])], grader, times_graded_before=lambda concept: 1
    )

    asked = [question for _, question, _ in grader.requests[0][0].questions]
    assert asked == ["What does pop do?", "What does peek do?", "What are stacks used for?"]
    first = results["concepts"][0]["seatwork"][0]
    assert first["verdict"] == "wrong"
    assert first["notes_quote"] == "Pop removes the item at the top of the stack."


def test_unsure_answers_are_not_counted_in_linos_score(stacks):
    grader = FakeGrader(
        [
            verdict("q1", "correct", "the last plate you put on is the first one you take off"),
            verdict("q2", "correct", "Push puts a plate on top"),
            verdict("q3", "wrong", "Pop removes the bottom item"),  # not said: becomes unsure
        ]
    )

    results = grade([lesson(stacks, PLATES)], grader)

    concept_results = results["concepts"][0]
    assert [item["verdict"] for item in concept_results["seatwork"]][2] == "unsure"
    assert (concept_results["correct"], concept_results["asked"], concept_results["out_of"]) == (
        2,
        3,
        2,
    )
    assert results["score"] == {"correct": 2, "out_of": 2}


def test_not_taught_answers_still_count_in_linos_score(stacks):
    grader = FakeGrader(
        [verdict("q1", "not_taught"), verdict("q2", "not_taught"), verdict("q3", "not_taught")]
    )

    assert grade([lesson(stacks, PLATES)], grader)["score"] == {"correct": 0, "out_of": 3}
