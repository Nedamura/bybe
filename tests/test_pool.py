"""Tests for the Active Pool and ticking concepts in the Library (DEC-029, step 5.3b)."""

from datetime import timedelta

import test_progress_awards as awards
from conftest import sign_up_and_in
from test_progress_awards import DAY_1, DAY_2, NOTES, session

from bybe.extensions import db
from bybe.models import Concept, ConceptProgress, StudyModule, User

# The same fixtures as the award tests: a fake grader, a settable clock, and four concepts
grader, clock, concept_ids = awards.grader, awards.clock, awards.concept_ids

POOL_URL = "/api/pool"
DAY_5 = DAY_1 + timedelta(days=4)  # 2 December
DAY_7 = DAY_1 + timedelta(days=6)  # 4 December


def module_of(concept_ids):
    return db.session.get(Concept, concept_ids[0]).study_module_id


def new_module(user_id, title="Algorithms"):
    module = StudyModule(user_id=user_id, title=title, content=NOTES)
    module.concepts.append(Concept(position=1, title="Sorting", content=NOTES))
    db.session.add(module)
    db.session.commit()
    return module.id


def add(client, module_id):
    return client.post(POOL_URL, json={"module_id": module_id})


def tick(client, concept_id, included):
    module_id = db.session.get(Concept, concept_id).study_module_id
    url = f"/api/modules/{module_id}/concepts/{concept_id}"
    return client.patch(url, json={"included": included})


def memory_of(client, concept_id):
    db.session.expire_all()
    return db.session.scalar(
        db.select(ConceptProgress).where(
            ConceptProgress.user_id == client.user.id, ConceptProgress.concept_id == concept_id
        )
    )


# ---------------------------------------------------------------- the pool


def test_a_new_student_has_an_empty_pool(client):
    assert client.get(POOL_URL).get_json() == {"modules": [], "max_modules": 3}


def test_adding_a_module_puts_it_in_the_pool(client, clock, concept_ids):
    module_id = module_of(concept_ids)

    response = add(client, module_id)

    assert response.status_code == 201
    assert response.get_json()["modules"] == [
        {"id": module_id, "title": "Data structures", "concept_count": 4, "included_count": 4}
    ]
    assert client.get(f"/api/modules/{module_id}").get_json()["in_pool"] is True
    assert client.get("/api/modules").get_json()["modules"][0]["in_pool"] is True


def test_adding_the_same_module_twice_changes_nothing(client, clock, concept_ids):
    add(client, module_of(concept_ids))

    response = add(client, module_of(concept_ids))

    assert len(response.get_json()["modules"]) == 1


def test_a_fourth_module_does_not_fit(client, clock):
    for n in range(3):
        add(client, new_module(client.user.id, f"Module {n}"))

    response = add(client, new_module(client.user.id, "One too many"))

    assert response.status_code == 409
    assert response.get_json()["error_code"] == "POOL_FULL"
    assert len(client.get(POOL_URL).get_json()["modules"]) == 3


def test_another_students_module_cannot_be_added(client, clock):
    other = User(username="other", password_hash="not a real hash")
    db.session.add(other)
    db.session.commit()

    assert add(client, new_module(other.id)).status_code == 404
    assert add(client, "1").status_code == 404
    assert client.post(POOL_URL, json={}).status_code == 404


def test_removing_a_module_keeps_it_in_the_library(client, clock, concept_ids):
    module_id = module_of(concept_ids)
    add(client, module_id)

    response = client.delete(f"{POOL_URL}/{module_id}")

    assert response.status_code == 200
    assert response.get_json()["modules"] == []
    assert client.get(f"/api/modules/{module_id}").get_json()["in_pool"] is False


def test_removing_a_module_not_in_the_pool_is_not_found(client, clock, concept_ids):
    assert client.delete(f"{POOL_URL}/{module_of(concept_ids)}").status_code == 404


def test_the_pool_needs_sign_in(anonymous_client):
    assert anonymous_client.get(POOL_URL).status_code == 401
    assert anonymous_client.post(POOL_URL, json={"module_id": 1}).status_code == 401


def test_each_students_pool_is_their_own(app, client, clock, concept_ids):
    add(client, module_of(concept_ids))
    other = sign_up_and_in(app, "other")

    assert other.get(POOL_URL).get_json()["modules"] == []
    assert other.delete(f"{POOL_URL}/{module_of(concept_ids)}").status_code == 404


# ---------------------------------------------------------------- pausing and returning


def test_teaching_in_the_pool_keeps_a_concept_active(client, grader, clock, concept_ids):
    add(client, module_of(concept_ids))

    session(client, concept_ids)

    assert memory_of(client, concept_ids[0]).set_aside_on is None


def test_teaching_outside_the_pool_sets_the_concept_aside(client, grader, clock, concept_ids):
    session(client, concept_ids)

    assert str(memory_of(client, concept_ids[0]).set_aside_on) == "2026-11-28"


def test_removing_a_module_sets_its_learned_concepts_aside(client, grader, clock, concept_ids):
    add(client, module_of(concept_ids))
    session(client, concept_ids)
    clock.now = DAY_2
    session(client, concept_ids)  # up to the 3-day step

    client.delete(f"{POOL_URL}/{module_of(concept_ids)}")

    memory = memory_of(client, concept_ids[0])
    assert (memory.step, str(memory.set_aside_on)) == (1, "2026-11-29")
    assert memory_of(client, concept_ids[1]) is None  # never taught: nothing to remember


def test_returning_a_module_makes_its_concepts_due_today(client, grader, clock, concept_ids):
    add(client, module_of(concept_ids))
    session(client, concept_ids)
    clock.now = DAY_2
    session(client, concept_ids)  # step 1, due on 2 December
    client.delete(f"{POOL_URL}/{module_of(concept_ids)}")
    clock.now = DAY_7

    add(client, module_of(concept_ids))

    memory = memory_of(client, concept_ids[0])
    assert memory.step == 1  # its place on the ladder is kept
    assert (str(memory.next_review_on), memory.set_aside_on) == ("2026-12-04", None)


def test_a_set_aside_day_counts_from_when_it_was_first_set_aside(
    client, grader, clock, concept_ids
):
    add(client, module_of(concept_ids))
    session(client, concept_ids)
    client.delete(f"{POOL_URL}/{module_of(concept_ids)}")
    clock.now = DAY_5

    tick(client, concept_ids[0], False)  # already set aside since day 1

    assert str(memory_of(client, concept_ids[0]).set_aside_on) == "2026-11-28"


# ---------------------------------------------------------------- ticking in the Library


def test_concepts_start_ticked(client, clock, concept_ids):
    concepts = client.get(f"/api/modules/{module_of(concept_ids)}").get_json()["concepts"]

    assert [concept["included"] for concept in concepts] == [True, True, True, True]


def test_unticking_a_concept(client, clock, concept_ids):
    add(client, module_of(concept_ids))

    response = tick(client, concept_ids[1], False)

    assert response.status_code == 200
    assert response.get_json()["included"] is False
    assert client.get(POOL_URL).get_json()["modules"][0]["included_count"] == 3
    assert memory_of(client, concept_ids[1]) is None  # never taught: nothing to freeze


def test_unticking_a_learned_concept_sets_it_aside(client, grader, clock, concept_ids):
    add(client, module_of(concept_ids))
    session(client, concept_ids)
    clock.now = DAY_2

    tick(client, concept_ids[0], False)

    memory = memory_of(client, concept_ids[0])
    assert (memory.step, str(memory.set_aside_on)) == (0, "2026-11-29")


def test_ticking_it_again_makes_it_due_today(client, grader, clock, concept_ids):
    add(client, module_of(concept_ids))
    session(client, concept_ids)
    tick(client, concept_ids[0], False)
    clock.now = DAY_5

    tick(client, concept_ids[0], True)

    memory = memory_of(client, concept_ids[0])
    assert (str(memory.next_review_on), memory.set_aside_on) == ("2026-12-02", None)


def test_ticking_outside_the_pool_keeps_it_set_aside(client, grader, clock, concept_ids):
    session(client, concept_ids)  # module not in the pool
    tick(client, concept_ids[0], False)

    tick(client, concept_ids[0], True)

    assert str(memory_of(client, concept_ids[0]).set_aside_on) == "2026-11-28"


def test_returning_a_module_leaves_unticked_concepts_aside(client, grader, clock, concept_ids):
    add(client, module_of(concept_ids))
    session(client, concept_ids)
    tick(client, concept_ids[0], False)
    client.delete(f"{POOL_URL}/{module_of(concept_ids)}")
    clock.now = DAY_5

    add(client, module_of(concept_ids))

    assert str(memory_of(client, concept_ids[0]).set_aside_on) == "2026-11-28"


def test_an_unticked_concept_can_still_be_taught(client, grader, clock, concept_ids):
    tick(client, concept_ids[0], False)

    session(client, concept_ids)  # finishes normally

    assert memory_of(client, concept_ids[0]).times_graded == 1


def test_ticking_needs_true_or_false(client, clock, concept_ids):
    response = tick(client, concept_ids[0], "no")

    assert response.status_code == 400
    assert "included" in response.get_json()["errors"]


def test_ticking_a_concept_of_another_module_is_not_found(client, clock, concept_ids):
    other_module = new_module(client.user.id)
    url = f"/api/modules/{other_module}/concepts/{concept_ids[0]}"

    assert client.patch(url, json={"included": False}).status_code == 404
    assert db.session.get(Concept, concept_ids[0]).included is True


def test_another_student_cannot_tick_my_concepts(app, client, clock, concept_ids):
    other = sign_up_and_in(app, "other")
    url = f"/api/modules/{module_of(concept_ids)}/concepts/{concept_ids[0]}"

    assert other.patch(url, json={"included": False}).status_code == 404
