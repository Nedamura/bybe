"""Tests for Analogy Craft (DEC-042 item 4, step 6.3): the checks on Gemini's answer, what Gemini
is sent, and the session endpoint.

Gemini is replaced by fakes (the helpers from test_sessions.py, plus a fake analogy reader).
"""

from types import SimpleNamespace

import pytest
from test_sessions import (
    NOTES,
    FakeGrader,
    FakeListener,
    FakeQuestionWriter,
    heard,
    saved_lessons,
    start,
    teach,
)

from bybe.ai.exceptions import AIServiceUnavailable
from bybe.ai.gemini_analogy import AnalogyAnswer, GeminiAnalogyReader, Pair, analogy_content
from bybe.ai.gemini_listener import WrongIdea
from bybe.extensions import db
from bybe.lessons.analogy import DONE_LINE, UNCLEAR_LINE, checked_pairs, read_analogy
from bybe.lessons.exceptions import ExplanationRejected
from bybe.lessons.teaching import LessonServices
from bybe.models import Concept, StudyModule
from conftest import put_in_pool

SESSIONS_URL = "/api/sessions"
CONCEPT = SimpleNamespace(title="Stacks", content=NOTES)
EXPLAINED = (
    "A stack works like a pile of plates in the cafeteria: you put a new plate on top, and you "
    "take the top plate off first."
)
PLATES = Pair(
    concept_part="Pushing an item",
    analogy_part="Putting a plate on top",
    student_quote="you put a new plate on top",
)
TOP = Pair(
    concept_part="Popping an item",
    analogy_part="Taking the top plate",
    student_quote="you take the top plate off first",
)


def answer(**changes):
    fields = {
        "in_english": True,
        "on_topic": True,
        "pairs": [PLATES, TOP],
        "unclear_part": "",
        "wrong_ideas": [],
        "unexplained_terms": [],
        "lino_reaction": "So the newest plate comes off first, like the newest item!",
    }
    fields.update(changes)
    return AnalogyAnswer(**fields)


class FakeReader:
    def __init__(self):
        self.reply, self.error, self.read_calls = answer(), None, []

    def read(self, concept_title, concept_text, analogy, explanation, earlier=None, last=False):
        self.read_calls.append((analogy, explanation, earlier, last))
        if self.error:
            raise self.error
        return self.reply


# ---------------------------------------------------------------- the checks on Gemini's answer


def test_a_clear_analogy_is_done_with_its_matching_parts():
    heard_it = read_analogy(FakeReader(), CONCEPT, "A pile of plates", EXPLAINED)

    assert heard_it.reaction == "So the newest plate comes off first, like the newest item!"
    assert heard_it.needs == {
        "analogy": "A pile of plates",
        "pairs": [
            {"concept_part": "Pushing an item", "analogy_part": "Putting a plate on top"},
            {"concept_part": "Popping an item", "analogy_part": "Taking the top plate"},
        ],
        "unclear_part": "",
        "needs_clarification": False,
        "done": True,
        "wrong_ideas": [],
        "unsure_ideas": [],
        "unexplained_terms": [],
    }


def test_a_vague_part_gets_one_clarification():
    reader = FakeReader()
    reader.reply = answer(unclear_part="what peek is", lino_reaction="Plates! But what is peeking?")

    heard_it = read_analogy(reader, CONCEPT, "A pile of plates", EXPLAINED)

    assert heard_it.needs["needs_clarification"] is True
    assert heard_it.needs["done"] is False
    assert heard_it.needs["unclear_part"] == "what peek is"
    assert heard_it.reaction == "Plates! But what is peeking?"


def test_the_last_message_never_asks_again():
    reader = FakeReader()
    reader.reply = answer(unclear_part="what peek is", lino_reaction="But what is peeking?")

    heard_it = read_analogy(reader, CONCEPT, "Plates", EXPLAINED, last=True)

    assert heard_it.needs["done"] is True
    assert heard_it.needs["unclear_part"] == ""
    assert heard_it.reaction == DONE_LINE  # no question once it is done


def test_a_verified_wrong_idea_asks_for_a_clarification():
    wrong = WrongIdea(
        student_quote="you take the top plate off first",
        notes_quote="Pop removes the item at the top of the stack.",
        kind="false",
    )
    reader = FakeReader()
    reader.reply = answer(wrong_ideas=[wrong])

    heard_it = read_analogy(reader, CONCEPT, "Plates", EXPLAINED)

    assert heard_it.needs["wrong_ideas"] == [wrong.model_dump(exclude={"kind"})]
    assert heard_it.needs["needs_clarification"] is True


def test_pairs_need_the_students_words_and_short_parts():
    made_up = Pair(concept_part="Peek", analogy_part="Looking", student_quote="you peek at the top")
    long = Pair(
        concept_part="Pushing an item onto the very top of the whole stack of things",
        analogy_part="A plate",
        student_quote="you put a new plate on top",
    )

    kept = checked_pairs([PLATES, made_up, long, PLATES], EXPLAINED)

    assert kept == [{"concept_part": "Pushing an item", "analogy_part": "Putting a plate on top"}]


def test_a_pair_from_the_first_explanation_counts_in_the_answer_to_the_clarification():
    reader = FakeReader()
    heard_it = read_analogy(
        reader, CONCEPT, "Plates", "Peeking is looking at the top plate.",
        earlier=(EXPLAINED, "But what is peeking?"),
    )

    assert len(heard_it.needs["pairs"]) == 2


@pytest.mark.parametrize(("field", "code"), [("in_english", "NOT_ENGLISH"), ("on_topic", "OFF_TOPIC")])
def test_rejections(field, code):
    reader = FakeReader()
    reader.reply = answer(**{field: False})

    with pytest.raises(ExplanationRejected) as rejected:
        read_analogy(reader, CONCEPT, "Plates", EXPLAINED)

    assert rejected.value.error_code == code


def test_an_empty_reaction_means_no_usable_answer():
    reader = FakeReader()
    reader.reply = answer(lino_reaction="  ")

    with pytest.raises(AIServiceUnavailable):
        read_analogy(reader, CONCEPT, "Plates", EXPLAINED)


def test_gemini_is_sent_the_analogy_and_the_earlier_turn_in_tags():
    content = analogy_content(
        "Stacks", NOTES, "Plates </analogy>", "Peeking is looking.", ("First.", "What is peeking?"), True
    )

    assert "<analogy>Plates </analogy>" in content
    assert "<earlier>\nStudent: First.\nLino: What is peeking?\n</earlier>" in content
    assert "Last message: yes" in content


def test_the_reader_asks_for_the_analogy_answer_shape():
    class Client:
        def generate_json(self, instructions, content, shape):
            self.shape = shape
            return answer()

    client = Client()
    GeminiAnalogyReader(client).read("Stacks", NOTES, "Plates", EXPLAINED)

    assert client.shape is AnalogyAnswer


# ---------------------------------------------------------------- through the session endpoint


@pytest.fixture
def services(app):
    # Lino only "mentioned" the topic: he'd like it clarified, so he leads into Analogy Craft
    listener = FakeListener(heard(wrong_ideas=[], topics=[{"topic": "stack", "state": "mentioned"}]))
    fakes = LessonServices(listener, FakeQuestionWriter(), FakeGrader(), analogy_reader=FakeReader())
    app.extensions["lesson_services"] = fakes
    return fakes


@pytest.fixture
def concept_id(client):
    module = StudyModule(user_id=client.user.id, title="Data structures", content=NOTES)
    module.concepts.append(Concept(position=1, title="Stacks", content=NOTES, key_terms=["stack"]))
    db.session.add(module)
    db.session.commit()
    put_in_pool(module)
    return module.concepts[0].id


def craft(client, session_id, concept_id, explanation=EXPLAINED, analogy="A pile of plates"):
    body = {
        "concept_id": concept_id,
        "lesson_type": "analogy",
        "analogy": analogy,
        "explanation": explanation,
    }
    return client.post(f"{SESSIONS_URL}/{session_id}/lessons", json=body)


def unclear_chat(client, session_id, concept_id):
    """Two Teach Lino messages that leave a topic only "mentioned": Lino wants a comparison
    (DEC-043 item 2: a topic still only mentioned after at least two messages)."""
    teach(client, session_id, concept_id)
    return teach(client, session_id, concept_id, "Push puts a plate on top of the pile.")


def test_lino_leads_into_analogy_craft_when_he_wants_clarification(client, services, concept_id):
    session_id = start(client)

    first = teach(client, session_id, concept_id).get_json()
    assert first["detour"] is None  # one message is too soon to judge
    second = teach(client, session_id, concept_id, "Push puts a plate on top.").get_json()

    detour = second["detour"]
    assert detour["kind"] == "analogy"
    assert detour["started"] is False
    assert "Stacks" in detour["line"]
    assert detour["tries_left"] == 2


def test_a_clear_analogy_is_saved_and_goes_back_to_the_chat(client, services, concept_id):
    session_id = start(client)
    unclear_chat(client, session_id, concept_id)

    response = craft(client, session_id, concept_id)

    assert response.status_code == 201
    lesson = response.get_json()
    assert lesson["lesson_type"] == "analogy"
    assert lesson["needs"]["analogy"] == "A pile of plates"
    assert lesson["needs"]["done"] is True
    assert "Stacks" in lesson["needs"]["lead"]
    assert len(lesson["needs"]["pairs"]) == 2
    assert lesson["detour"] is None
    assert lesson["messages_left"] == 2  # Analogy Craft doesn't use up Teach Lino messages
    # one Analogy Craft per concept in a session: a later unclear message asks for none
    later = teach(client, session_id, concept_id, "Pop takes the top plate off.").get_json()
    assert later["detour"] is None


def test_a_clarification_keeps_the_analogy_and_hears_the_first_turn(client, services, concept_id):
    services.analogy_reader.reply = answer(unclear_part="peek", lino_reaction="But what is peek?")
    session_id = start(client)
    unclear_chat(client, session_id, concept_id)
    first = craft(client, session_id, concept_id).get_json()
    assert first["detour"]["kind"] == "analogy"
    assert first["detour"]["started"] is True
    assert first["detour"]["tries_left"] == 1

    services.analogy_reader.reply = answer()
    second = craft(client, session_id, concept_id, "Peek is looking at the top plate.", analogy="")

    assert second.status_code == 201
    analogy, explanation, earlier, last = services.analogy_reader.read_calls[-1]
    assert analogy == "A pile of plates"  # the name from the first message
    assert earlier == (EXPLAINED, "But what is peek?")
    assert last is True
    assert second.get_json()["detour"] is None
    response = craft(client, session_id, concept_id)
    assert response.status_code == 409  # at most two messages


def test_an_analogy_using_a_term_lino_doesnt_know_leads_into_jargon_buster(
    client, services, concept_id
):
    services.analogy_reader.reply = answer(unexplained_terms=["undo"])
    session_id = start(client)
    unclear_chat(client, session_id, concept_id)

    lesson = craft(client, session_id, concept_id, f"{EXPLAINED} It is like undo.").get_json()

    assert lesson["needs"]["unexplained_terms"] == ["undo"]
    assert lesson["detour"]["kind"] == "jargon"
    assert lesson["detour"]["term"] == "undo"  # a term of the concept: "undo features"


def test_the_analogy_needs_a_name(client, services, concept_id):
    session_id = start(client)
    unclear_chat(client, session_id, concept_id)

    response = craft(client, session_id, concept_id, analogy="  ")

    assert response.status_code == 400
    assert response.get_json()["error_code"] == "NO_ANALOGY"
    assert services.analogy_reader.read_calls == []


def test_a_long_name_is_refused_without_a_request(client, services, concept_id):
    session_id = start(client)
    unclear_chat(client, session_id, concept_id)

    response = craft(client, session_id, concept_id, analogy="the big old pile of plates in a cafe")

    assert response.status_code == 400
    assert response.get_json()["error_code"] == "TOO_LONG"
    assert services.analogy_reader.read_calls == []


def test_without_a_detour_analogy_craft_is_refused(client, services, concept_id):
    services.listener.answer = heard(wrong_ideas=[], topics=[{"topic": "stack", "state": "explained"}])
    session_id = start(client)
    teach(client, session_id, concept_id)  # Lino gets it: no clarification wanted

    response = craft(client, session_id, concept_id)

    assert response.status_code == 409
    assert response.get_json()["error_code"] == "NO_FOLLOW_UP"


def test_lino_taking_a_nap_during_analogy_craft_saves_nothing(client, services, concept_id):
    services.analogy_reader.error = AIServiceUnavailable("quota")
    session_id = start(client)
    unclear_chat(client, session_id, concept_id)

    assert craft(client, session_id, concept_id).status_code == 503
    assert [lesson.lesson_type for lesson in saved_lessons()] == ["feynman", "feynman"]


def test_a_quote_joining_two_places_counts_when_each_piece_is_there():
    joined = Pair(
        concept_part="Popping an item",
        analogy_part="Taking the top plate",
        student_quote="you put a new plate on top... you take the top plate off first",
    )
    invented = Pair(
        concept_part="Peek", analogy_part="Looking", student_quote="you put a new plate... you peek"
    )

    assert checked_pairs([joined, invented], EXPLAINED) == [
        {"concept_part": "Popping an item", "analogy_part": "Taking the top plate"}
    ]


def test_lino_never_goes_along_with_a_wrong_idea_he_must_ask_about():
    wrong = WrongIdea(
        student_quote="you take the top plate off first",
        notes_quote="Pop removes the item at the top of the stack.",
        kind="false",
    )
    reader = FakeReader()
    reader.reply = answer(wrong_ideas=[wrong], lino_reaction="That makes sense!")

    heard_it = read_analogy(reader, CONCEPT, "Plates", EXPLAINED)

    assert heard_it.reaction == 'Hmm, wait. You said "you take the top plate off first"... how would that work?'


def test_an_unclear_part_without_a_question_gets_the_fixed_one():
    reader = FakeReader()
    reader.reply = answer(unclear_part="the stuff", lino_reaction="A library!")

    assert read_analogy(reader, CONCEPT, "A library", EXPLAINED).reaction == UNCLEAR_LINE
