"""Tests for the Active Pool and ticking concepts in the Library (DEC-029, steps 5.3b and 5.4b).

The Library prepares modules; all teaching happens in the Active Pool, and a module's concepts can
be ticked only while it is out of the pool ("Amendment: simpler Library and Active Pool").
The concept_ids fixture's module ("Data structures") starts in the pool.
"""

from datetime import date, timedelta

import test_progress_awards as awards
from conftest import sign_up_and_in
from test_progress_awards import DAY_1, DAY_2, NOTES, session
from test_sessions import finish, start, teach

from bybe.extensions import db
from bybe.models import Concept, ConceptProgress, StudyModule, TeachingAttempt, User

# The same fixtures as the award tests: a fake grader, a settable clock, and four concepts
grader, clock, concept_ids = awards.grader, awards.clock, awards.concept_ids

POOL_URL = "/api/pool"
TODAY = date(2026, 11, 28)  # DAY_1 in Manila
DAY_5 = DAY_1 + timedelta(days=4)  # 2 December
DAY_7 = DAY_1 + timedelta(days=6)  # 4 December


def module_of(concept_ids):
    return db.session.get(Concept, concept_ids[0]).study_module_id


def new_module(user_id, title="Algorithms"):
    """A module in the Library, not in the pool."""
    module = StudyModule(user_id=user_id, title=title, content=NOTES)
    module.concepts.append(Concept(position=1, title="Sorting", content=NOTES))
    db.session.add(module)
    db.session.commit()
    return module.id


def add(client, module_id):
    return client.post(POOL_URL, json={"module_id": module_id})


def remove(client, module_id):
    return client.delete(f"{POOL_URL}/{module_id}")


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


def remember(client, concept_id, due_in_days, wrong_idea=False):
    """Give Lino a memory of a concept, due in `due_in_days` days (negative: overdue)."""
    db.session.add(
        ConceptProgress(
            user_id=client.user.id,
            concept_id=concept_id,
            step=1,
            next_review_on=TODAY + timedelta(days=due_in_days),
            last_graded_on=TODAY - timedelta(days=3),
            times_graded=1,
            last_correct=2,
            last_out_of=3,
            open_needs={"wrong_ideas": [{"student_quote": "x"}] if wrong_idea else []},
        )
    )
    db.session.commit()


# ---------------------------------------------------------------- the pool


def test_a_new_student_has_an_empty_pool(client):
    assert client.get(POOL_URL).get_json() == {
        "modules": [],
        "max_modules": 3,
        "next_up_module_id": None,
    }


def test_the_pool_shows_what_each_module_needs(client, clock, concept_ids):
    module_id = module_of(concept_ids)

    modules = client.get(POOL_URL).get_json()["modules"]
    # The lesson the module's next session would teach (DEC-044): its first new concept
    next_lesson = modules[0].pop("next_lesson")
    assert (next_lesson["concept_id"], next_lesson["reason"]) == (concept_ids[0], "new")
    assert modules == [
        {
            "id": module_id,
            "title": "Data structures",
            "subject_area": "General Computing",
            "concept_count": 4,
            "included_count": 4,
            "introduced_count": 0,
            "counts": {"needs_fixing": 0, "due": 0, "new": 4},
        }
    ]
    assert client.get(f"/api/modules/{module_id}").get_json()["in_pool"] is True
    assert client.get("/api/modules").get_json()["modules"][0]["in_pool"] is True


def test_adding_a_module_from_the_library(client, clock, concept_ids):
    library_module = new_module(client.user.id)

    response = add(client, library_module)

    assert response.status_code == 201
    assert [module["title"] for module in response.get_json()["modules"]] == [
        "Data structures",
        "Algorithms",
    ]


def test_adding_the_same_module_twice_changes_nothing(client, clock, concept_ids):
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

    response = remove(client, module_id)

    assert response.status_code == 200
    assert response.get_json()["modules"] == []
    assert client.get(f"/api/modules/{module_id}").get_json()["in_pool"] is False


def test_removing_a_module_not_in_the_pool_is_not_found(client, clock):
    assert remove(client, new_module(client.user.id)).status_code == 404


def test_the_pool_needs_sign_in(anonymous_client):
    assert anonymous_client.get(POOL_URL).status_code == 401
    assert anonymous_client.post(POOL_URL, json={"module_id": 1}).status_code == 401
    assert anonymous_client.get(f"{POOL_URL}/1/concepts").status_code == 401


def test_each_students_pool_is_their_own(app, client, clock, concept_ids):
    other = sign_up_and_in(app, "other")

    assert other.get(POOL_URL).get_json()["modules"] == []
    assert remove(other, module_of(concept_ids)).status_code == 404
    assert other.get(f"{POOL_URL}/{module_of(concept_ids)}/concepts").status_code == 404


# ---------------------------------------------------------------- teaching only in the pool


def test_teaching_in_the_pool_keeps_a_concept_active(client, grader, clock, concept_ids):
    session(client, concept_ids)

    assert memory_of(client, concept_ids[0]).set_aside_on is None


def test_a_concept_outside_the_pool_cannot_be_taught(client, grader, clock, concept_ids):
    remove(client, module_of(concept_ids))
    session_id = start(client)

    response = teach(client, session_id, concept_ids[0])

    assert response.status_code == 409
    assert response.get_json()["error_code"] == "NOT_IN_POOL"
    assert db.session.scalars(db.select(TeachingAttempt)).all() == []


def test_an_unticked_concept_cannot_be_taught(client, grader, clock, concept_ids):
    remove(client, module_of(concept_ids))
    tick(client, concept_ids[0], False)
    add(client, module_of(concept_ids))

    response = teach(client, start(client), concept_ids[0])

    assert response.get_json()["error_code"] == "NOT_IN_POOL"


def test_lessons_are_still_graded_if_the_module_leaves_before_finish(
    client, grader, clock, concept_ids
):
    session_id = start(client)
    teach(client, session_id, concept_ids[0])
    remove(client, module_of(concept_ids))

    assert finish(client, session_id).status_code == 200

    memory = memory_of(client, concept_ids[0])
    assert (memory.times_graded, str(memory.set_aside_on)) == (1, "2026-11-28")


# ---------------------------------------------------------------- pausing and returning


def test_removing_a_module_sets_its_learned_concepts_aside(client, grader, clock, concept_ids):
    session(client, concept_ids)
    clock.now = DAY_2
    session(client, concept_ids)  # up to the 3-day step

    remove(client, module_of(concept_ids))

    memory = memory_of(client, concept_ids[0])
    assert (memory.step, str(memory.set_aside_on)) == (1, "2026-11-29")
    assert memory_of(client, concept_ids[1]) is None  # never taught: nothing to remember


def test_returning_makes_what_came_due_while_paused_due_today(client, grader, clock, concept_ids):
    session(client, concept_ids)
    clock.now = DAY_2
    session(client, concept_ids)  # step 1, due on 2 December
    remove(client, module_of(concept_ids))
    clock.now = DAY_7  # 4 December: it came due while paused

    add(client, module_of(concept_ids))

    memory = memory_of(client, concept_ids[0])
    assert memory.step == 1  # its place on the ladder is kept
    assert (str(memory.next_review_on), memory.set_aside_on) == ("2026-12-04", None)


def test_returning_soon_keeps_review_dates_that_have_not_come(client, grader, clock, concept_ids):
    session(client, concept_ids)
    clock.now = DAY_2
    session(client, concept_ids)  # step 1, due on 2 December
    remove(client, module_of(concept_ids))  # a quick edit: remove and return the same day

    add(client, module_of(concept_ids))

    memory = memory_of(client, concept_ids[0])
    assert (str(memory.next_review_on), memory.set_aside_on) == ("2026-12-02", None)


def test_a_set_aside_day_counts_from_when_it_was_first_set_aside(
    client, grader, clock, concept_ids
):
    session(client, concept_ids)
    remove(client, module_of(concept_ids))
    clock.now = DAY_5

    tick(client, concept_ids[0], False)

    assert str(memory_of(client, concept_ids[0]).set_aside_on) == "2026-11-28"


def test_returning_a_module_leaves_unticked_concepts_aside(client, grader, clock, concept_ids):
    session(client, concept_ids)
    remove(client, module_of(concept_ids))
    tick(client, concept_ids[0], False)
    clock.now = DAY_5

    add(client, module_of(concept_ids))

    assert str(memory_of(client, concept_ids[0]).set_aside_on) == "2026-11-28"


# ---------------------------------------------------------------- ticking in the Library


def test_concepts_start_ticked(client, clock, concept_ids):
    concepts = client.get(f"/api/modules/{module_of(concept_ids)}").get_json()["concepts"]

    assert [concept["included"] for concept in concepts] == [True, True, True, True]


def test_ticking_is_refused_while_the_module_is_in_the_pool(client, clock, concept_ids):
    response = tick(client, concept_ids[1], False)

    assert response.status_code == 409
    assert response.get_json() == {
        "error_code": "MODULE_IN_POOL",
        "error": "Remove this module from Studying Now to change its concepts.",
    }
    assert db.session.get(Concept, concept_ids[1]).included is True


def test_unticking_a_concept_in_the_library(client, clock, concept_ids):
    remove(client, module_of(concept_ids))

    response = tick(client, concept_ids[1], False)

    assert response.status_code == 200
    assert response.get_json()["included"] is False
    add(client, module_of(concept_ids))
    assert client.get(POOL_URL).get_json()["modules"][0]["included_count"] == 3


def test_ticking_needs_true_or_false(client, clock, concept_ids):
    response = tick(client, concept_ids[0], "no")

    assert response.status_code == 400
    assert "included" in response.get_json()["errors"]


def test_ticking_a_concept_of_another_module_is_not_found(client, clock, concept_ids):
    other_module = new_module(client.user.id)
    url = f"/api/modules/{other_module}/concepts/{concept_ids[0]}"

    assert client.patch(url, json={"included": False}).status_code == 404


def test_another_student_cannot_tick_my_concepts(app, client, clock, concept_ids):
    other = sign_up_and_in(app, "other")
    url = f"/api/modules/{module_of(concept_ids)}/concepts/{concept_ids[0]}"

    assert other.patch(url, json={"included": False}).status_code == 404


# ---------------------------------------------------------------- what a pool module needs


def test_a_pool_modules_concepts_are_grouped_by_what_they_need(client, clock, concept_ids):
    remember(client, concept_ids[3], due_in_days=0, wrong_idea=True)  # needs fixing
    remember(client, concept_ids[1], due_in_days=-2)  # 2 days overdue
    remember(client, concept_ids[0], due_in_days=3)  # not due yet: practice

    reply = client.get(f"{POOL_URL}/{module_of(concept_ids)}/concepts").get_json()

    assert reply["title"] == "Data structures"
    assert reply["concepts"] == [
        {
            "concept_id": concept_ids[3],
            "title": "Trees",
            "status": "needs_fixing",
            "next_review_on": "2026-11-28",
            "days_overdue": 0,
            "mastery_points": 2,
        },
        {
            "concept_id": concept_ids[1],
            "title": "Queues",
            "status": "due",
            "next_review_on": "2026-11-26",
            "days_overdue": 2,
            "mastery_points": 1,  # 2 points, less 2 overdue days, never below 1
        },
        {
            "concept_id": concept_ids[2],
            "title": "Lists",
            "status": "new",
            "next_review_on": None,
            "days_overdue": 0,
            "mastery_points": 0,
        },
        {
            "concept_id": concept_ids[0],
            "title": "Stacks",
            "status": "practice",
            "next_review_on": "2026-12-01",
            "days_overdue": 0,
            "mastery_points": 2,
        },
    ]
    counts = client.get(POOL_URL).get_json()["modules"][0]["counts"]
    assert counts == {"needs_fixing": 1, "due": 1, "new": 1}


def test_unticked_concepts_are_not_listed(client, clock, concept_ids):
    remove(client, module_of(concept_ids))
    tick(client, concept_ids[0], False)
    add(client, module_of(concept_ids))

    reply = client.get(f"{POOL_URL}/{module_of(concept_ids)}/concepts").get_json()

    assert concept_ids[0] not in [concept["concept_id"] for concept in reply["concepts"]]


def test_a_module_not_in_the_pool_has_no_concept_list(client, clock):
    assert client.get(f"{POOL_URL}/{new_module(client.user.id)}/concepts").status_code == 404
