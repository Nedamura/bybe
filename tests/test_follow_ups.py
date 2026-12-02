"""Tests for choosing Lino's follow-up from his state (DEC-042 item 2, step 6.1).

Plain stand-ins for saved lessons are enough: choosing reads only their lesson type, explanation,
needs, and simplicity, and never asks Gemini.
"""

from types import SimpleNamespace

from bybe.lessons.follow_ups import JARGON_LINES, choose_follow_up, jargon_offer, open_terms
from bybe.lessons.lesson_kinds import busted_terms, latest_teach_needs

WRONG = {"student_quote": "pop takes the bottom plate", "notes_quote": "Pop removes the top item."}


def message(explanation="A stack is a pile of plates.", simplicity=0.8, **needs):
    """A Teach Lino message with its needs (anything not given is empty)."""
    fields = {
        "wrong_ideas": [],
        "corrected_ideas": [],
        "unexplained_terms": [],
        "topics": {},
        "lino_gets_it": False,
    }
    fields.update(needs)
    return SimpleNamespace(
        lesson_type="feynman", explanation=explanation, needs=fields, simplicity=simplicity
    )


def jargon(term, understood):
    return SimpleNamespace(
        lesson_type="jargon",
        explanation="It means something.",
        needs={"term": term, "understood": understood, "wrong_ideas": []},
        simplicity=None,
    )


# ---------------------------------------------------------------- the order of Lino's states


def test_no_follow_up_before_any_teach_lino_message():
    assert choose_follow_up([]) is None


def test_a_word_lino_didnt_understand_gives_jargon_buster():
    lessons = [message("The LIFO rule decides it.", unexplained_terms=["LIFO"])]

    assert choose_follow_up(lessons) == {"kind": "jargon", "term": "LIFO"}


def test_a_believed_wrong_idea_stays_in_teach_lino():
    lessons = [message(unexplained_terms=["LIFO"], wrong_ideas=[WRONG])]

    assert choose_follow_up(lessons) is None


def test_a_corrected_wrong_idea_no_longer_blocks_a_follow_up():
    lessons = [
        message("pop takes the bottom plate", wrong_ideas=[WRONG]),
        message(
            "Sorry, pop takes the top plate, by the LIFO rule.",
            corrected_ideas=[WRONG["student_quote"]],
            unexplained_terms=["LIFO"],
        ),
    ]

    assert choose_follow_up(lessons) == {"kind": "jargon", "term": "LIFO"}


def test_types_not_built_yet_are_never_offered():
    unclear = [message(simplicity=0.2, topics={"push": "mentioned"})]
    confident = [message(lino_gets_it=True, topics={"push": "explained"})]

    assert choose_follow_up(unclear) is None  # Analogy Craft comes in step 6.3
    assert choose_follow_up(confident) is None  # Lino Tries It comes in step 6.4
    assert choose_follow_up(unclear, built=("jargon", "analogy")) == {
        "kind": "analogy",
        "term": None,
    }
    assert choose_follow_up(confident, built=("jargon", "tries_it")) == {
        "kind": "tries_it",
        "term": None,
    }


def test_a_word_comes_before_clarification_and_confidence():
    lessons = [message("By LIFO.", simplicity=0.2, lino_gets_it=True, unexplained_terms=["LIFO"])]

    assert choose_follow_up(lessons, built=("jargon", "analogy", "tries_it"))["kind"] == "jargon"


def test_clarification_comes_before_confidence():
    lessons = [message(simplicity=0.3, lino_gets_it=True)]

    assert choose_follow_up(lessons, built=("analogy", "tries_it"))["kind"] == "analogy"


def test_at_most_one_follow_up_per_concept_in_a_session():
    lessons = [message("By LIFO.", unexplained_terms=["LIFO"]), jargon("LIFO", understood=False)]

    assert choose_follow_up(lessons) is None


# ---------------------------------------------------------------- which words are still open


def test_a_word_used_again_without_being_flagged_is_no_longer_open():
    lessons = [
        message("It follows LIFO.", unexplained_terms=["LIFO"]),
        message("LIFO means the last one in is the first one out."),
    ]

    assert open_terms(lessons) == []


def test_a_word_not_mentioned_again_stays_open():
    lessons = [
        message("It follows LIFO.", unexplained_terms=["LIFO"]),
        message("Push puts a plate on top."),
    ]

    assert open_terms(lessons) == ["LIFO"]


def test_the_most_recent_word_comes_first_without_repeats():
    lessons = [
        message("LIFO and the call stack.", unexplained_terms=["LIFO", "call stack"]),
        message("Again LIFO, and a stack frame.", unexplained_terms=["lifo", "stack frame"]),
    ]

    assert open_terms(lessons) == ["stack frame", "lifo", "call stack"]


def test_a_busted_word_is_no_longer_open():
    lessons = [message("By LIFO.", unexplained_terms=["LIFO"]), jargon("lifo", understood=True)]

    assert open_terms(lessons) == []
    assert busted_terms(lessons) == {"lifo"}


def test_words_from_lino_s_memory_stay_open_unless_used_this_session():
    lessons = [message("Push puts a plate on the call stack.")]

    assert open_terms(lessons, remembered=["LIFO", "call stack"]) == ["LIFO"]
    assert choose_follow_up(lessons, remembered_terms=["LIFO"]) == {"kind": "jargon", "term": "LIFO"}


def test_the_conversation_state_comes_from_the_latest_teach_lino_message():
    lessons = [message(topics={"push": "explained"}), jargon("LIFO", understood=True)]

    assert latest_teach_needs(lessons)["topics"] == {"push": "explained"}
    assert latest_teach_needs([]) == {}


# ---------------------------------------------------------------- Lino's offer


def test_lino_offers_jargon_buster_in_his_own_words_the_same_each_time():
    concept = SimpleNamespace(id=4)

    offer = jargon_offer(concept, "foreign key", 3)

    assert offer == {
        "kind": "jargon",
        "term": "foreign key",
        "line": JARGON_LINES[4 % len(JARGON_LINES)].format(term="foreign key"),
        "tries_left": 3,
    }
    assert '"foreign key"' in offer["line"]
    assert jargon_offer(concept, "foreign key", 3) == offer
