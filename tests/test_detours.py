"""Tests for Lino's next step after every message: detours inside the Teach Lino chat (DEC-043,
step 6.6).

Plain stand-ins for saved lessons are enough: choosing reads only their lesson type, explanation,
needs, and simplicity, and never asks Gemini.
"""

from types import SimpleNamespace

from bybe.lessons.detours import (
    DETOUR_MAX_PER_CONCEPT,
    detours_in,
    lead_line,
    next_detour,
)
from bybe.lessons.lesson_kinds import busted_terms, latest_teach_needs

CONFIG = {"JARGON_MAX_MESSAGES": 3, "ANALOGY_MAX_MESSAGES": 2}
CONCEPT = SimpleNamespace(
    id=4,
    title="Stacks",
    content="A stack follows LIFO: the last item in is the first out. Each call stack frame...",
)
WRONG = {"student_quote": "pop takes the bottom plate", "notes_quote": "the last item in"}


def chat(explanation="A stack is a pile of plates.", simplicity=0.8, **needs):
    """A Teach Lino message with its needs (anything not given is empty)."""
    fields = {"wrong_ideas": [], "corrected_ideas": [], "unexplained_terms": [], "topics": {}}
    fields.update(needs)
    return SimpleNamespace(
        lesson_type="feynman", explanation=explanation, needs=fields, simplicity=simplicity
    )


def jargon(term, understood, **needs):
    fields = {"term": term, "understood": understood, "wrong_ideas": [], "unexplained_terms": []}
    fields.update(needs)
    return SimpleNamespace(lesson_type="jargon", explanation="It means...", needs=fields,
                           simplicity=None)


def analogy(done, **needs):
    fields = {"analogy": "Plates", "pairs": [], "done": done, "needs_clarification": not done,
              "wrong_ideas": [], "unexplained_terms": []}
    fields.update(needs)
    return SimpleNamespace(lesson_type="analogy", explanation="Like plates...", needs=fields,
                           simplicity=None)


def step(lessons, built=("jargon", "analogy")):
    return next_detour(lessons, CONCEPT, CONFIG, built)


# ---------------------------------------------------------------- after a Teach Lino message


def test_nothing_before_any_message():
    assert step([]) is None


def test_a_term_of_the_concept_he_didnt_understand_starts_jargon_buster():
    lessons = [chat("It follows LIFO.", unexplained_terms=["LIFO"])]

    assert step(lessons) == {"kind": "jargon", "term": "LIFO", "started": False}


def test_a_word_that_isnt_in_the_notes_is_not_worth_a_detour():
    lessons = [chat("Like a Pringles can.", unexplained_terms=["Pringles"])]

    assert step(lessons) is None


def test_a_believed_wrong_idea_keeps_the_chat_going():
    lessons = [chat("By LIFO.", unexplained_terms=["LIFO"], wrong_ideas=[WRONG])]

    assert step(lessons) is None


def test_nothing_needed_means_no_detour_whatever_the_limits():
    assert step([chat(topics={"push": "explained"})]) is None


def test_a_mentioned_topic_asks_for_an_analogy_after_two_messages():
    first = chat(topics={"push": "mentioned"})

    assert step([first]) is None  # one message is too soon to judge
    assert step([first, chat(topics={"push": "mentioned"})]) == {
        "kind": "analogy", "term": None, "started": False,
    }


def test_a_hard_to_follow_explanation_asks_for_an_analogy_at_once():
    assert step([chat(simplicity=0.3)])["kind"] == "analogy"


def test_lino_tries_it_when_he_is_confident_once_it_is_built():
    confident = [chat(lino_gets_it=True)]

    assert step(confident) is None
    assert step(confident, built=("jargon", "analogy", "tries_it"))["kind"] == "tries_it"


# ---------------------------------------------------------------- inside a detour


def test_a_word_not_understood_yet_gets_another_try():
    lessons = [chat("By LIFO.", unexplained_terms=["LIFO"]), jargon("LIFO", understood=False)]

    assert step(lessons) == {"kind": "jargon", "term": "LIFO", "started": True}


def test_out_of_tries_goes_back_to_the_chat():
    lessons = [chat("By LIFO.", unexplained_terms=["LIFO"])] + [
        jargon("LIFO", understood=False) for _ in range(3)
    ]

    assert step(lessons) is None


def test_a_busted_word_goes_back_to_the_chat():
    lessons = [chat("By LIFO.", unexplained_terms=["LIFO"]), jargon("LIFO", understood=True)]

    assert step(lessons) is None


def test_an_analogy_that_uses_a_word_he_doesnt_know_leads_into_jargon_buster():
    lessons = [
        chat(topics={"push": "mentioned"}),
        chat(topics={"push": "mentioned"}),
        analogy(done=False, unexplained_terms=["call stack"]),
    ]

    assert step(lessons) == {"kind": "jargon", "term": "call stack", "started": False}


def test_an_unfinished_analogy_goes_on_to_its_clarification():
    lessons = [chat(simplicity=0.3), analogy(done=False)]

    assert step(lessons) == {"kind": "analogy", "term": None, "started": True}


def test_a_detour_waiting_for_its_own_answer_goes_on_despite_a_wrong_idea():
    lessons = [chat(simplicity=0.3), analogy(done=False, wrong_ideas=[WRONG])]

    assert step(lessons)["started"] is True


# ---------------------------------------------------------------- limits are a ceiling


def test_one_analogy_per_concept_in_a_session():
    lessons = [chat(simplicity=0.3), analogy(done=True), chat(simplicity=0.3)]

    assert step(lessons) is None


def test_the_same_word_is_never_asked_about_twice():
    lessons = [
        chat("By LIFO.", unexplained_terms=["LIFO"]),
        jargon("LIFO", understood=True),
        chat("LIFO again.", unexplained_terms=["lifo"]),
    ]

    assert step(lessons) is None


def test_at_most_three_detours_per_concept_counting_skips():
    lessons = [
        chat("By LIFO.", unexplained_terms=["LIFO"]),
        jargon("LIFO", understood=True),
        chat(simplicity=0.3),
        analogy(done=True),
        chat("A frame.", unexplained_terms=["frame"], skipped={"kind": "jargon", "term": "frame"}),
        chat("The call stack.", unexplained_terms=["call stack"]),
    ]

    assert DETOUR_MAX_PER_CONCEPT == 3
    assert step(lessons) is None


def test_a_skipped_detour_lets_the_chat_go_on_and_isnt_chosen_again():
    skipped = chat("By LIFO.", unexplained_terms=["LIFO"], skipped={"kind": "jargon", "term": "LIFO"})

    assert step([skipped]) is None
    assert step([skipped, chat("LIFO.", unexplained_terms=["LIFO"])]) is None


# ---------------------------------------------------------------- the pieces


def test_detours_are_runs_of_messages_of_one_kind_and_word():
    lessons = [
        chat(),
        jargon("LIFO", understood=False),
        jargon("LIFO", understood=True),
        jargon("frame", understood=True),
        chat(),
        analogy(done=True),
    ]

    found = [(kind, term, len(messages)) for kind, term, messages in detours_in(lessons)]
    assert found == [("jargon", "LIFO", 2), ("jargon", "frame", 1), ("analogy", None, 1)]


def test_the_conversation_state_comes_from_the_latest_teach_lino_message():
    lessons = [chat(topics={"push": "explained"}), jargon("LIFO", understood=True)]

    assert latest_teach_needs(lessons)["topics"] == {"push": "explained"}
    assert busted_terms(lessons) == {"lifo"}


def test_lino_leads_into_a_detour_in_his_own_words():
    assert '"LIFO"' in lead_line("jargon", CONCEPT, "LIFO")
    assert "Stacks" in lead_line("analogy", CONCEPT)
