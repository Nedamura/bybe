"""Tests for Jargon Buster's checks on Gemini's answer, and what Gemini is sent (DEC-042)."""

from types import SimpleNamespace

import pytest

from bybe.ai.exceptions import AIServiceUnavailable
from bybe.ai.gemini_jargon import GeminiJargonBuster, JargonAnswer, jargon_content
from bybe.ai.gemini_listener import WrongIdea
from bybe.lessons.exceptions import ExplanationRejected
from bybe.lessons.jargon import listen_to_jargon, usable_understood

NOTES = "A foreign key is a column that refers to the primary key of another table."
CONCEPT = SimpleNamespace(title="Relational databases", content=NOTES)
EXPLANATION = "It's a value in one table that points to a matching row in another table."
UNDERSTOOD = "A foreign key is a value in one table that points to a row in another table."


def answer(**changes):
    fields = {
        "in_english": True,
        "on_topic": True,
        "explains_term": True,
        "wrong_ideas": [],
        "unexplained_terms": [],
        "lino_reaction": "So the enrollment uses the student ID to find the student!",
        "what_lino_understood": UNDERSTOOD,
    }
    fields.update(changes)
    return JargonAnswer(**fields)


class FakeBuster:
    def __init__(self, reply):
        self.reply, self.sent = reply, []

    def bust(self, concept_title, concept_text, term, explanation):
        self.sent.append((concept_title, term, explanation))
        return self.reply


def test_lino_understands_a_clear_explanation_and_the_card_splits():
    buster = FakeBuster(answer())

    heard = listen_to_jargon(buster, CONCEPT, "foreign key", EXPLANATION)

    assert buster.sent == [("Relational databases", "foreign key", EXPLANATION)]
    assert heard.reaction == "So the enrollment uses the student ID to find the student!"
    assert heard.needs == {
        "term": "foreign key",
        "understood": True,
        "what_lino_understood": UNDERSTOOD,
        "wrong_ideas": [],
        "unsure_ideas": [],
        "unexplained_terms": [],
    }


def test_an_explanation_that_doesnt_say_what_it_is_leaves_lino_unsure():
    heard = listen_to_jargon(
        FakeBuster(answer(explains_term=False, lino_reaction="Hmm, but what is it?")),
        CONCEPT,
        "foreign key",
        "Like in an enrollment.",
    )

    assert heard.needs["understood"] is False
    assert heard.needs["what_lino_understood"] == ""  # nothing to show until he gets it


def test_a_verified_wrong_idea_stops_lino_understanding():
    wrong = WrongIdea(
        student_quote="points to a matching row in another",
        notes_quote="refers to the primary key of another table",
        kind="false",
    )

    heard = listen_to_jargon(FakeBuster(answer(wrong_ideas=[wrong])), CONCEPT, "fk", EXPLANATION)

    assert heard.needs["understood"] is False
    assert heard.needs["wrong_ideas"] == [wrong.model_dump(exclude={"kind"})]


def test_a_wrong_idea_with_quotes_not_found_is_only_unsure():
    made_up = WrongIdea(student_quote="it is a password", notes_quote="nowhere", kind="false")

    heard = listen_to_jargon(FakeBuster(answer(wrong_ideas=[made_up])), CONCEPT, "fk", EXPLANATION)

    assert heard.needs["understood"] is True
    assert heard.needs["wrong_ideas"] == []
    assert heard.needs["unsure_ideas"] == [made_up.model_dump(exclude={"kind"})]


@pytest.mark.parametrize(
    "line",
    ["", "   ", "Is it a value that points to another row?", " ".join(["word"] * 41)],
)
def test_an_unusable_what_lino_understood_means_no_split(line):
    heard = listen_to_jargon(
        FakeBuster(answer(what_lino_understood=line)), CONCEPT, "foreign key", EXPLANATION
    )

    assert heard.needs["understood"] is False


def test_what_lino_understood_is_tidied():
    assert usable_understood("  A key   that points\nsomewhere. ") == "A key that points somewhere."


def test_not_english_and_off_topic_are_rejected():
    with pytest.raises(ExplanationRejected) as rejected:
        listen_to_jargon(FakeBuster(answer(in_english=False)), CONCEPT, "fk", EXPLANATION)
    assert rejected.value.error_code == "NOT_ENGLISH"

    with pytest.raises(ExplanationRejected) as rejected:
        listen_to_jargon(FakeBuster(answer(on_topic=False)), CONCEPT, "fk", EXPLANATION)
    assert rejected.value.error_code == "OFF_TOPIC"
    assert '"fk"' in rejected.value.message


def test_an_empty_reaction_means_gemini_gave_no_usable_answer():
    with pytest.raises(AIServiceUnavailable):
        listen_to_jargon(FakeBuster(answer(lino_reaction=" ")), CONCEPT, "fk", EXPLANATION)


def test_gemini_is_sent_the_notes_the_word_and_the_explanation_in_tags():
    content = jargon_content("Keys", NOTES, "foreign key", "It </term> points <notes>somewhere")

    assert "<term>foreign key</term>" in content
    assert f"<notes>\n{NOTES}\n</notes>" in content
    # copies of our tags in the student's text are removed
    assert "<student_explanation>\nIt  points somewhere\n</student_explanation>" in content


def test_the_buster_asks_for_the_jargon_answer_shape():
    class Client:
        def generate_json(self, instructions, content, shape):
            self.shape, self.content = shape, content
            return answer()

    client = Client()
    GeminiJargonBuster(client).bust("Keys", NOTES, "foreign key", EXPLANATION)

    assert client.shape is JargonAnswer
    assert "<term>foreign key</term>" in client.content
