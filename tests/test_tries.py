"""Tests for Lino Tries It (DEC-042 item 4, a detour by DEC-043; step 6.4): the checks on
Gemini's attempt, the Mermaid text, picking, and the session endpoints.

Gemini is replaced by fakes (the helpers from test_sessions.py, plus a fake trier).
"""

import pytest
from test_sessions import (
    NOTES,
    FakeGrader,
    FakeListener,
    FakeQuestionWriter,
    finish,
    heard,
    saved_lessons,
    start,
    teach,
)

from bybe.ai.exceptions import AIServiceUnavailable
from bybe.ai.gemini_tries import Edge, GeminiTrier, Node, Output, Row, Table, TryAnswer, Version
from bybe.extensions import db
from bybe.lessons.teaching import LessonServices
from bybe.lessons.tries import checked_try, mermaid_text
from bybe.models import Concept, LinoTry, StudyModule
from conftest import put_in_pool

SESSIONS_URL = "/api/sessions"
TAUGHT = ["A stack is a pile of plates: you push onto the top and pop from the top."]


def empty(**fields):
    base = {"tables": [], "caption": "", "code_lines": [], "outputs": [], "nodes": [], "edges": []}
    base.update(fields)
    return Version(**base)


def code_try(**changes):
    fields = {
        "fits": True,
        "format": "code",
        "opening": "I wanted to add 2, 3, and 5, but I ended up with 5. Which line caused that?",
        "first_attempt": empty(
            code_lines=["for score in [2, 3, 5]:", "    total = 0", "    total += score"],
            outputs=[Output(label="Add 2", value="2"), Output(label="Add 5", value="5")],
        ),
        "statements": [],
        "mistake": 1,
        "hint": "Watch what happens to the previous total at the start of each iteration.",
        "fixed_attempt": empty(
            code_lines=["total = 0", "for score in [2, 3, 5]:", "    total += score"],
            outputs=[Output(label="Add 5", value="10")],
        ),
        "fixed_line": "I moved the reset outside the loop. Now I end up with 10.",
        "explanation": "Resetting total inside the loop erased the previous sum every time.",
        "student_quote": "you push onto the top",
    }
    fields.update(changes)
    return TryAnswer(**fields)


def table_try(**changes):
    table = Table(
        title="Enrollments",
        columns=["student_id", "course_id", "Lino's decision"],
        rows=[Row(cells=["S01", "CS101", "Accepted"]), Row(cells=["S02", "CS101", "Rejected"])],
        highlight_row=1,
    )
    fixed = table.model_copy(deep=True)
    fixed.rows[1].cells[2] = "Accepted"  # his decision changes
    fields = code_try(
        format="table",
        first_attempt=empty(tables=[table], caption="Both rows point to the same course."),
        fixed_attempt=empty(tables=[fixed]),
        statements=["CS101 exists.", "S01's enrollment points to CS101.", "Only one row can."],
        mistake=2,
    ).model_dump()
    fields.update(changes)
    return TryAnswer(**fields)


def flowchart_try(**changes):
    nodes = [
        Node(id="a", label="Score = 75", kind="input"),
        Node(id="b", label="Is score > 75?", kind="decision"),
        Node(id="c", label="Pass", kind="outcome"),
        Node(id="d", label='Needs "practice"', kind="outcome"),
    ]
    edges = [
        Edge(source="a", target="b", label=""),
        Edge(source="b", target="c", label="Yes"),
        Edge(source="b", target="d", label="No"),
    ]
    fixed_nodes = [node.model_copy() for node in nodes]
    fixed_nodes[1] = Node(id="b", label="Is score at least 75?", kind="decision")
    fields = code_try(
        format="flowchart",
        first_attempt=empty(nodes=nodes, edges=edges),
        fixed_attempt=empty(nodes=fixed_nodes, edges=edges),
        mistake=1,
    ).model_dump()
    fields.update(changes)
    return TryAnswer(**fields)


# ---------------------------------------------------------------- checking Gemini's attempt


def test_a_usable_code_attempt_is_kept():
    content = checked_try(code_try(), TAUGHT)

    assert content["format"] == "code"
    assert content["first_attempt"]["code_lines"][1] == "    total = 0"  # indentation kept
    assert content["mistake"] == 1
    assert content["student_quote"] == "you push onto the top"


def test_a_quote_the_student_never_wrote_is_dropped():
    assert checked_try(code_try(student_quote="a queue is first in"), TAUGHT)["student_quote"] == ""


def test_a_table_needs_matching_cells_and_two_to_four_statements():
    assert checked_try(table_try(), TAUGHT)["statements"][2] == "Only one row can."
    bad_row = table_try().first_attempt.model_copy(deep=True)
    bad_row.tables[0].rows[0].cells.append("extra")
    assert checked_try(table_try(first_attempt=bad_row), TAUGHT) is None
    assert checked_try(table_try(statements=["Only one."]), TAUGHT) is None


def test_the_mistake_must_be_one_of_the_parts():
    assert checked_try(code_try(mistake=7), TAUGHT) is None
    assert checked_try(table_try(mistake=3), TAUGHT) is None


def test_no_fit_or_missing_lines_means_no_try():
    assert checked_try(code_try(fits=False), TAUGHT) is None
    assert checked_try(code_try(hint="  "), TAUGHT) is None
    assert checked_try(code_try(first_attempt=empty(code_lines=["x = 1"])), TAUGHT) is None


def test_a_flowchart_gets_safe_ids_and_mermaid_text_built_by_code():
    content = checked_try(flowchart_try(), TAUGHT)
    flowchart = content["first_attempt"]

    assert [node["id"] for node in flowchart["nodes"]] == ["n1", "n2", "n3", "n4"]
    assert flowchart["nodes"][1]["label"] == "Is score > 75?"  # kept: it matters
    assert flowchart["nodes"][3]["label"] == 'Needs "practice"'
    assert flowchart["mermaid"] == mermaid_text(flowchart)
    assert flowchart["mermaid"].splitlines() == [
        "flowchart LR",
        '  n1["Score = 75"]:::input',
        '  n2["Is score #gt; 75?"]:::decision',
        '  n3["Pass"]:::outcome',
        '  n4["Needs #quot;practice#quot;"]:::outcome',
        "  n1 --> n2",
        "  n2 -->|yes| n3",
        "  n2 -->|no| n4",
    ]


def test_a_fix_that_doesnt_change_the_mistaken_part_means_no_try():
    unchanged_code = code_try(fixed_attempt=code_try().first_attempt)
    table = table_try()
    unchanged_table = table_try(fixed_attempt=table.first_attempt)
    flowchart = flowchart_try()
    unchanged_flow = flowchart_try(fixed_attempt=flowchart.first_attempt)

    assert checked_try(unchanged_code, TAUGHT) is None
    assert checked_try(unchanged_table, TAUGHT) is None
    assert checked_try(unchanged_flow, TAUGHT) is None


def test_moving_a_line_out_of_a_loop_counts_as_a_change():
    # "    total = 0" inside the loop and "total = 0" before it are different lines
    assert checked_try(code_try(), TAUGHT) is not None


def test_a_flowchart_arrow_to_a_missing_node_is_refused():
    broken = flowchart_try().first_attempt.model_copy(deep=True)
    broken.edges.append(Edge(source="a", target="zzz", label=""))

    assert checked_try(flowchart_try(first_attempt=broken), TAUGHT) is None


def test_the_trier_asks_for_the_try_answer_shape():
    class Client:
        def generate_json(self, instructions, content, shape):
            self.shape, self.content = shape, content
            return code_try()

    client = Client()
    GeminiTrier(client).attempt("Stacks", NOTES, TAUGHT)

    assert client.shape is TryAnswer
    assert "<taught>" in client.content and TAUGHT[0] in client.content


# ---------------------------------------------------------------- through the session endpoints


class FakeTrier:
    def __init__(self):
        self.reply, self.error, self.calls, self.preferred = code_try(), None, [], []
        self.replies = []  # answers to give first, in order (then self.reply)

    def attempt(self, concept_title, concept_text, taught, prefer=None):
        self.calls.append(list(taught))
        self.preferred.append(prefer)
        if self.error:
            raise self.error
        return self.replies.pop(0) if self.replies else self.reply


@pytest.fixture
def services(app):
    # Lino gets it: every topic explained, no wrong idea; so he wants to try it himself
    listener = FakeListener(heard(wrong_ideas=[], topics=[{"topic": "stack", "state": "explained"}]))
    fakes = LessonServices(listener, FakeQuestionWriter(), FakeGrader(), trier=FakeTrier())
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


def start_try(client, session_id, concept_id):
    return client.post(f"{SESSIONS_URL}/{session_id}/tries", json={"concept_id": concept_id})


def pick(client, session_id, try_id, choice):
    return client.post(f"{SESSIONS_URL}/{session_id}/tries/{try_id}/pick", json={"choice": choice})


def test_when_lino_gets_it_he_leads_into_lino_tries_it(client, services, concept_id):
    session_id = start(client)

    lesson = teach(client, session_id, concept_id).get_json()

    assert lesson["needs"]["lino_gets_it"] is True
    assert lesson["detour"]["kind"] == "tries_it"
    assert lesson["detour"]["started"] is False
    assert lesson["detour"]["line"]


def test_his_attempt_is_sent_without_the_answer(client, services, concept_id):
    session_id = start(client)
    teach(client, session_id, concept_id)

    response = start_try(client, session_id, concept_id)

    assert response.status_code == 201
    data = response.get_json()
    attempt = data["try"]
    assert attempt["format"] == "code"
    assert attempt["choices"] == ["for score in [2, 3, 5]:", "    total = 0", "    total += score"]
    assert attempt["lead"]  # the line he started the detour with
    for hidden in ("mistake", "fixed_attempt", "explanation", "fixed_line"):
        assert hidden not in attempt
    assert attempt["hint"] == ""
    assert data["detour"] == {**data["detour"], "kind": "tries_it", "started": True}
    assert services.trier.calls == [[saved_lessons()[0].explanation]]  # what was taught


def test_a_wrong_pick_gets_the_hint_and_a_right_one_the_fix(client, services, concept_id):
    session_id = start(client)
    teach(client, session_id, concept_id)
    try_id = start_try(client, session_id, concept_id).get_json()["try"]["id"]

    wrong = pick(client, session_id, try_id, 0).get_json()
    assert wrong["right"] is False
    assert wrong["try"]["hint"].startswith("Watch what happens")
    assert "fixed_attempt" not in wrong["try"]
    assert wrong["detour"]["kind"] == "tries_it"  # still trying

    right = pick(client, session_id, try_id, 1).get_json()
    assert right["right"] is True
    assert right["try"]["solved"] is True
    assert right["try"]["spotted"] is True
    assert right["try"]["fixed_line"].startswith("I moved the reset")
    assert right["detour"] is None  # back to the chat
    assert pick(client, session_id, try_id, 1).status_code == 409


def test_after_three_wrong_picks_lino_shows_the_mistake(client, services, concept_id):
    session_id = start(client)
    teach(client, session_id, concept_id)
    try_id = start_try(client, session_id, concept_id).get_json()["try"]["id"]

    pick(client, session_id, try_id, 0)
    pick(client, session_id, try_id, 2)
    last = pick(client, session_id, try_id, 0).get_json()

    assert last["try"]["solved"] is True
    assert last["try"]["spotted"] is False
    assert last["try"]["mistake"] == 1


def test_a_pick_outside_the_parts_is_refused(client, services, concept_id):
    session_id = start(client)
    teach(client, session_id, concept_id)
    try_id = start_try(client, session_id, concept_id).get_json()["try"]["id"]

    response = pick(client, session_id, try_id, 9)

    assert response.status_code == 400
    assert response.get_json()["error_code"] == "BAD_PICK"


def test_no_fitting_format_ends_the_detour(client, services, concept_id):
    services.trier.reply = code_try(fits=False)
    session_id = start(client)
    teach(client, session_id, concept_id)

    data = start_try(client, session_id, concept_id).get_json()

    assert data["try"]["fits"] is False
    assert "format" not in data["try"]
    assert data["detour"] is None
    # once per concept in a session: Lino doesn't try again after the next message
    assert teach(client, session_id, concept_id).get_json()["detour"] is None


def test_only_when_lino_is_leading_into_it(client, services, concept_id):
    services.listener.answer = heard(wrong_ideas=[], topics=[{"topic": "stack", "state": "not_yet"}])
    session_id = start(client)
    teach(client, session_id, concept_id)

    response = start_try(client, session_id, concept_id)

    assert response.status_code == 409
    assert response.get_json()["error_code"] == "NO_FOLLOW_UP"
    assert services.trier.calls == []


def test_a_started_try_cant_be_started_again(client, services, concept_id):
    session_id = start(client)
    teach(client, session_id, concept_id)
    start_try(client, session_id, concept_id)

    assert start_try(client, session_id, concept_id).status_code == 409


def test_skipping_a_try_goes_back_to_the_chat(client, services, concept_id):
    session_id = start(client)
    teach(client, session_id, concept_id)
    try_id = start_try(client, session_id, concept_id).get_json()["try"]["id"]

    response = client.post(f"{SESSIONS_URL}/{session_id}/detours/skip", json={"concept_id": concept_id})

    assert response.get_json() == {"detour": None}
    assert db.session.get(LinoTry, try_id).skipped is True
    assert pick(client, session_id, try_id, 1).status_code == 409


def test_lino_taking_a_nap_saves_no_try(client, services, concept_id):
    services.trier.error = AIServiceUnavailable("quota")
    session_id = start(client)
    teach(client, session_id, concept_id)

    assert start_try(client, session_id, concept_id).status_code == 503
    assert db.session.scalar(db.select(LinoTry)) is None


def test_picking_is_not_teaching(client, services, concept_id):
    session_id = start(client)
    teach(client, session_id, concept_id)
    try_id = start_try(client, session_id, concept_id).get_json()["try"]["id"]
    pick(client, session_id, try_id, 1)

    finish(client, session_id)

    assert [lesson.lesson_type for lesson in saved_lessons()] == ["feynman"]
    assert len(services.grader.requests[0][0].explanations) == 1


def test_the_session_lists_its_tries_while_open(client, services, concept_id):
    session_id = start(client)
    teach(client, session_id, concept_id)
    try_id = start_try(client, session_id, concept_id).get_json()["try"]["id"]

    session = client.get(f"{SESSIONS_URL}/{session_id}").get_json()

    assert [attempt["id"] for attempt in session["tries"]] == [try_id]
    assert session["detours"][str(concept_id)]["kind"] == "tries_it"


# ---------------------------------------------------------------- asking again, once


def test_an_unusable_attempt_that_fits_is_asked_for_once_more(client, services, concept_id):
    unusable = code_try(mistake=9)  # Gemini says it fits, but the checks refuse it
    services.trier.replies = [unusable]
    session_id = start(client)
    teach(client, session_id, concept_id)

    data = start_try(client, session_id, concept_id).get_json()

    assert len(services.trier.calls) == 2
    assert data["try"]["fits"] is True


def test_a_no_fit_is_not_asked_again(client, services, concept_id):
    services.trier.reply = code_try(fits=False)
    session_id = start(client)
    teach(client, session_id, concept_id)

    start_try(client, session_id, concept_id)

    assert len(services.trier.calls) == 1


def test_gemini_is_asked_for_a_format_only_when_one_is_given():
    from bybe.ai.gemini_tries import tries_content

    assert "Use this format" not in tries_content("Stacks", NOTES, TAUGHT)
    assert tries_content("Stacks", NOTES, TAUGHT, "flowchart").endswith("Use this format: flowchart")
    assert "Use this format" not in tries_content("Stacks", NOTES, TAUGHT, "poem")
