"""Tests for bite-sized sessions (DEC-044, step 7.9j): a session plans one concept, chosen by the
same order as before (a wrong idea to fix, then the most overdue review, then the next new
concept); "Choose what to teach" takes exactly one; and the pool tells each module's next lesson.
"""

import test_progress_awards as awards
from test_planner import add_to_pool, module_of, plan, remember

from bybe.extensions import db
from bybe.models import Concept

grader, clock, concept_ids = awards.grader, awards.clock, awards.concept_ids
POOL_URL = "/api/pool"


def test_a_new_module_plans_only_its_first_concept(client, clock, concept_ids):
    lessons = plan(client)["lessons"]

    assert [(lesson["concept_id"], lesson["reason"]) for lesson in lessons] == [
        (concept_ids[0], "new")
    ]


def test_a_wrong_idea_to_fix_comes_first(client, clock, concept_ids):
    remember(client, concept_ids[2], due_in_days=-1, wrong_idea=True)
    remember(client, concept_ids[1], due_in_days=-3)

    lessons = plan(client)["lessons"]

    assert [lesson["concept_id"] for lesson in lessons] == [concept_ids[2]]
    assert lessons[0]["needs_fixing"] is True


def test_the_most_overdue_review_comes_before_new_concepts(client, clock, concept_ids):
    remember(client, concept_ids[0], due_in_days=-1)
    remember(client, concept_ids[1], due_in_days=-4)

    assert [lesson["concept_id"] for lesson in plan(client)["lessons"]] == [concept_ids[1]]


def test_choosing_what_to_teach_takes_one_concept(client, clock, concept_ids):
    module_id = module_of(concept_ids)

    one = client.post("/api/sessions", json={"module_id": module_id, "concept_ids": [concept_ids[3]]})
    two = client.post(
        "/api/sessions", json={"module_id": module_id, "concept_ids": concept_ids[:2]}
    )

    assert one.status_code == 201
    assert [lesson["concept_id"] for lesson in one.get_json()["plan"]["lessons"]] == [concept_ids[3]]
    assert two.status_code == 400
    assert two.get_json()["error_code"] == "BAD_CHOICE"
    assert "one ticked concept" in two.get_json()["error"]


def test_the_pool_tells_each_module_s_next_lesson(client, clock, concept_ids):
    remember(client, concept_ids[0], due_in_days=5)  # learned, not due

    module = client.get(POOL_URL).get_json()["modules"][0]

    assert module["next_lesson"]["concept_id"] == concept_ids[1]
    assert module["next_lesson"]["concept_title"] == db.session.get(Concept, concept_ids[1]).title
    assert module["next_lesson"]["reason"] == "new"


def test_a_module_with_nothing_to_teach_today_has_no_next_lesson(client, clock, concept_ids):
    for concept_id in concept_ids:
        remember(client, concept_id, due_in_days=5)

    assert client.get(POOL_URL).get_json()["modules"][0]["next_lesson"] is None


def test_a_session_started_from_a_module_card_teaches_one_concept(client, clock, concept_ids):
    module_id = module_of(concept_ids)
    add_to_pool(client, module_id)

    started = client.post("/api/sessions", json={"module_id": module_id}).get_json()

    assert len(started["plan"]["lessons"]) == 1
