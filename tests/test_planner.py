"""Tests for the session builder (DEC-029, step 5.4a)."""

from datetime import date, timedelta

import pytest
import test_progress_awards as awards
from conftest import sign_up_and_in
from test_progress_awards import NOTES, session
from test_sessions import finish, start, teach

from bybe.extensions import db
from bybe.models import Concept, ConceptProgress, StudyModule, TeachingSession
from bybe.progress.planner import LINES

# The same fixtures as the award tests: a fake grader, a settable clock, and four concepts
grader, clock, concept_ids = awards.grader, awards.clock, awards.concept_ids

PLAN_URL = "/api/sessions/plan"
TODAY = date(2026, 11, 28)  # the test clock's first day (DAY_1) in Manila


@pytest.fixture(autouse=True)
def room_for_three(app):
    """These tests check the planner's order with room for three lessons. Since DEC-044 a session
    plans one (PLAN_MAX_LESSONS = 1): the first lesson of the same order, so the order still
    decides what a session teaches (tests/test_one_concept_sessions.py checks the one)."""
    app.config["PLAN_MAX_LESSONS"] = 3
    yield
    app.config["PLAN_MAX_LESSONS"] = 1


def plan(client):
    response = client.post(PLAN_URL)
    assert response.status_code == 200
    return response.get_json()


def planned(client):
    """[(concept id, reason)] in the plan."""
    return [(lesson["concept_id"], lesson["reason"]) for lesson in plan(client)["lessons"]]


def module_of(concept_ids):
    return db.session.get(Concept, concept_ids[0]).study_module_id


def add_to_pool(client, module_id):
    assert client.post("/api/pool", json={"module_id": module_id}).status_code == 201


def remember(client, concept_id, due_in_days, step=1, wrong_idea=False):
    """Give Lino a memory of a concept, due in `due_in_days` days (negative: overdue)."""
    db.session.add(
        ConceptProgress(
            user_id=client.user.id,
            concept_id=concept_id,
            step=step,
            next_review_on=TODAY + timedelta(days=due_in_days),
            last_graded_on=TODAY - timedelta(days=3),
            times_graded=1,
            last_correct=2,
            last_out_of=3,
            open_needs={"wrong_ideas": [{"student_quote": "x"}] if wrong_idea else []},
        )
    )
    db.session.commit()


def big_module(client, size, title="Big module"):
    module = StudyModule(user_id=client.user.id, title=title, content=NOTES)
    for position in range(1, size + 1):
        module.concepts.append(Concept(position=position, title=f"Topic {position}", content=NOTES))
    db.session.add(module)
    db.session.commit()
    return module


# ---------------------------------------------------------------- situations


def test_an_empty_pool_has_nothing_to_plan(client, clock):
    reply = plan(client)

    assert reply == {
        "lessons": [],
        "situation": "empty_pool",
        "lino_line": "Add a module to Studying Now so we can study together!",
        "overdue_count": 0,
        "next_review_on": None,
        "module": None,
    }


def test_a_pool_with_nothing_ticked(client, clock, concept_ids):
    add_to_pool(client, module_of(concept_ids))
    for concept_id in concept_ids:
        db.session.get(Concept, concept_id).included = False
    db.session.commit()

    assert plan(client)["situation"] == "nothing_ticked"


def test_everything_learned_and_nothing_due(client, clock, concept_ids):
    add_to_pool(client, module_of(concept_ids))
    for days, concept_id in enumerate(concept_ids, start=2):
        remember(client, concept_id, due_in_days=days)

    reply = plan(client)

    assert (reply["situation"], reply["lessons"]) == ("all_caught_up", [])
    assert reply["next_review_on"] == "2026-11-30"  # the soonest review


# ---------------------------------------------------------------- what is planned


def test_a_new_module_plans_its_first_three_concepts(client, clock, concept_ids):
    add_to_pool(client, module_of(concept_ids))

    reply = plan(client)

    assert reply["situation"] == "ready"
    assert [lesson["concept_title"] for lesson in reply["lessons"]] == ["Stacks", "Queues", "Lists"]
    first = reply["lessons"][0]
    assert first == {
        "concept_id": concept_ids[0],
        "concept_title": "Stacks",
        "module_id": module_of(concept_ids),
        "module_title": "Data structures",
        "reason": "new",
        "needs_fixing": False,
        "lesson_type": "feynman",
        "key_terms": first["key_terms"],
        "lino_line": first["lino_line"],
    }
    assert first["lino_line"] in [line.format(title="Stacks") for line in LINES["new"]]


def test_reviews_come_before_new_concepts(client, clock, concept_ids):
    add_to_pool(client, module_of(concept_ids))
    remember(client, concept_ids[2], due_in_days=0)

    assert planned(client) == [
        (concept_ids[2], "review"),
        (concept_ids[0], "new"),
        (concept_ids[1], "new"),
    ]


def test_at_most_two_reviews_while_new_concepts_wait(client, clock, concept_ids):
    add_to_pool(client, module_of(concept_ids))
    for concept_id in concept_ids[:3]:
        remember(client, concept_id, due_in_days=-1)

    assert [reason for _, reason in planned(client)] == ["review", "review", "new"]


def test_room_left_over_goes_to_more_reviews(client, clock, concept_ids):
    add_to_pool(client, module_of(concept_ids))
    for concept_id in concept_ids:
        remember(client, concept_id, due_in_days=-1)

    assert [reason for _, reason in planned(client)] == ["review", "review", "review"]


def test_a_wrong_idea_comes_first_then_the_most_overdue(client, clock, concept_ids):
    add_to_pool(client, module_of(concept_ids))
    remember(client, concept_ids[0], due_in_days=-1)
    remember(client, concept_ids[1], due_in_days=-5)
    remember(client, concept_ids[2], due_in_days=0, wrong_idea=True)

    lessons = plan(client)["lessons"]

    assert [lesson["concept_id"] for lesson in lessons][:2] == [concept_ids[2], concept_ids[1]]
    mixed_up = [line.format(title="Lists") for line in LINES["wrong_idea"]]
    assert lessons[0]["lino_line"] in mixed_up
    # The app tags it "Needs fixing" (screen brief 5); the other review is a plain review
    assert [lesson["needs_fixing"] for lesson in lessons][:2] == [True, False]


def test_a_concept_not_yet_due_is_not_planned(client, clock, concept_ids):
    add_to_pool(client, module_of(concept_ids))
    remember(client, concept_ids[0], due_in_days=1)

    assert concept_ids[0] not in [concept_id for concept_id, _ in planned(client)]


def test_unticked_concepts_are_not_planned(client, clock, concept_ids):
    add_to_pool(client, module_of(concept_ids))
    db.session.get(Concept, concept_ids[0]).included = False
    db.session.commit()

    assert [concept_id for concept_id, _ in planned(client)] == concept_ids[1:]


# ---------------------------------------------------------------- one module per session (DEC-037)


def plan_for(client, module_id):
    response = client.post(PLAN_URL, json={"module_id": module_id})
    assert response.status_code == 200
    return response.get_json()


def test_a_session_plans_from_one_module_only(client, clock, concept_ids):
    second = big_module(client, 2, "Added second")  # Data structures is already in the pool
    add_to_pool(client, second.id)

    reply = plan(client)  # no module: the Next up module

    assert {lesson["module_title"] for lesson in reply["lessons"]} == {"Data structures"}
    assert [lesson["concept_title"] for lesson in reply["lessons"]] == [
        "Stacks", "Queues", "Lists",
    ]
    assert reply["module"] == {"id": module_of(concept_ids), "title": "Data structures"}


def test_a_module_card_plans_from_its_own_module(client, clock, concept_ids):
    second = big_module(client, 2, "Added second")
    add_to_pool(client, second.id)

    reply = plan_for(client, second.id)

    assert [lesson["concept_title"] for lesson in reply["lessons"]] == ["Topic 1", "Topic 2"]
    assert reply["module"] == {"id": second.id, "title": "Added second"}
    assert reply["lino_line"] == "Today: 2 new ideas from Added second!"


def test_a_module_outside_studying_now_cannot_be_planned(client, clock, concept_ids):
    outside = big_module(client, 2, "Not added")

    response = client.post(PLAN_URL, json={"module_id": outside.id})

    assert response.status_code == 400
    assert response.get_json()["error_code"] == "NOT_IN_POOL"


def test_another_students_module_cannot_be_planned(app, client, clock, concept_ids):
    other = sign_up_and_in(app, "other")

    response = other.post(PLAN_URL, json={"module_id": module_of(concept_ids)})

    assert response.status_code == 404
    assert response.get_json()["error_code"] == "MODULE_NOT_FOUND"


def test_next_up_prefers_a_module_with_a_wrong_idea(client, clock, concept_ids):
    second = big_module(client, 2, "Added second")
    add_to_pool(client, second.id)
    remember(client, second.concepts[0].id, due_in_days=0, wrong_idea=True)

    assert plan(client)["module"]["title"] == "Added second"
    assert client.get("/api/pool").get_json()["next_up_module_id"] == second.id


def test_next_up_prefers_the_most_overdue_review(client, clock, concept_ids):
    second = big_module(client, 2, "Added second")
    add_to_pool(client, second.id)
    remember(client, concept_ids[0], due_in_days=-1)
    remember(client, second.concepts[0].id, due_in_days=-4)

    assert plan(client)["module"]["title"] == "Added second"


def test_next_up_otherwise_picks_the_module_studied_longest_ago(client, clock, concept_ids):
    second = big_module(client, 2, "Added second")
    add_to_pool(client, second.id)
    remember(client, concept_ids[0], due_in_days=5)  # Data structures was studied 3 days ago

    assert plan(client)["module"]["title"] == "Added second"  # never studied counts as longest


def test_next_up_skips_a_module_with_nothing_to_teach(client, clock, concept_ids):
    second = big_module(client, 1, "Added second")
    add_to_pool(client, second.id)
    remember(client, second.concepts[0].id, due_in_days=5)  # learned and not due yet

    assert plan(client)["module"]["title"] == "Data structures"


def test_catching_up_counts_only_the_chosen_modules_reviews(client, clock, concept_ids):
    behind = big_module(client, 10, "Behind")
    add_to_pool(client, behind.id)
    for concept in behind.concepts[:8]:
        remember(client, concept.id, due_in_days=-2)

    assert plan_for(client, behind.id)["situation"] == "catching_up"
    fresh = plan_for(client, module_of(concept_ids))
    assert fresh["situation"] == "ready"  # the other module's overdue reviews don't block it
    assert [lesson["reason"] for lesson in fresh["lessons"]] == ["new", "new", "new"]


def test_starting_a_session_from_a_module_card(client, clock, concept_ids):
    second = big_module(client, 2, "Added second")
    add_to_pool(client, second.id)

    response = client.post("/api/sessions", json={"module_id": second.id})

    assert response.status_code == 201
    saved = response.get_json()["plan"]
    assert saved["module"]["title"] == "Added second"
    assert [lesson["concept_title"] for lesson in saved["lessons"]] == ["Topic 1", "Topic 2"]


def test_the_pool_shows_how_many_concepts_were_introduced(client, clock, concept_ids):
    remember(client, concept_ids[0], due_in_days=0)
    remember(client, concept_ids[1], due_in_days=3)

    module = client.get("/api/pool").get_json()["modules"][0]

    assert (module["introduced_count"], module["included_count"]) == (2, 4)
    assert module["counts"] == {"needs_fixing": 0, "due": 1, "new": 2}


def test_many_overdue_reviews_mean_reviews_only(client, clock):
    module = big_module(client, 10)
    add_to_pool(client, module.id)
    for concept in module.concepts[:8]:
        remember(client, concept.id, due_in_days=-2)

    reply = plan(client)

    assert (reply["situation"], reply["overdue_count"]) == ("catching_up", 8)
    assert [lesson["reason"] for lesson in reply["lessons"]] == ["review", "review", "review"]


def test_seven_overdue_reviews_still_leave_room_for_new(client, clock):
    module = big_module(client, 10)
    add_to_pool(client, module.id)
    for concept in module.concepts[:7]:
        remember(client, concept.id, due_in_days=-2)

    reply = plan(client)

    assert reply["situation"] == "ready"
    assert [lesson["reason"] for lesson in reply["lessons"]] == ["review", "review", "new"]


def test_due_today_is_not_overdue(client, clock, concept_ids):
    add_to_pool(client, module_of(concept_ids))
    remember(client, concept_ids[0], due_in_days=0)

    assert plan(client)["overdue_count"] == 0


def test_lino_says_the_same_thing_all_day(client, clock, concept_ids):
    add_to_pool(client, module_of(concept_ids))

    assert plan(client) == plan(client)


# ---------------------------------------------------------------- the plan and the session


def test_previewing_a_plan_saves_nothing(client, clock, concept_ids):
    add_to_pool(client, module_of(concept_ids))

    plan(client)

    assert db.session.scalars(db.select(TeachingSession)).all() == []


def test_starting_a_session_saves_its_plan(client, clock, concept_ids):
    add_to_pool(client, module_of(concept_ids))
    expected = plan(client)

    session_id = start(client)
    db.session.get(Concept, concept_ids[0]).included = False  # the plan would change now
    db.session.commit()

    saved = client.get(f"/api/sessions/{session_id}").get_json()["plan"]
    assert saved == expected


def test_a_finished_plan_leads_to_reviews_later(client, grader, clock, concept_ids):
    add_to_pool(client, module_of(concept_ids))
    session(client, concept_ids, lessons=3)  # teach the three planned concepts
    clock.now = awards.DAY_2

    assert planned(client) == [
        (concept_ids[0], "review"),
        (concept_ids[1], "review"),
        (concept_ids[3], "new"),
    ]


def test_planning_needs_sign_in(anonymous_client):
    assert anonymous_client.post(PLAN_URL).status_code == 401


# ---------------------------------------------------------------- the caps


def test_four_concepts_share_six_seatwork_questions(client, grader, clock, concept_ids):
    grader.correct = 99  # every answer correct, so each concept's full share counts (DEC-039)

    results = session(client, concept_ids, lessons=4)["results"]

    assert sorted(concept["asked"] for concept in results["concepts"]) == [1, 1, 2, 2]


def test_a_session_holds_at_most_six_concepts(app, client, grader, clock):
    module = big_module(client, 7)
    add_to_pool(client, module.id)
    ids = [concept.id for concept in module.concepts]
    session_id = start(client)
    for concept_id in ids[:6]:
        assert teach(client, session_id, concept_id).status_code == 201
    # A reply about a concept already in the session still fits: the cap counts concepts
    assert teach(client, session_id, ids[0]).status_code == 201

    response = teach(client, session_id, ids[6])

    assert response.status_code == 409
    assert response.get_json()["error_code"] == "SESSION_FULL"
    assert len(db.session.get(TeachingSession, session_id).attempts) == 7


# ---------------------------------------------------------------- Choose what to teach


def choose(client, module_id, concept_ids):
    return client.post("/api/sessions", json={"module_id": module_id, "concept_ids": concept_ids})


def test_choosing_what_to_teach_plans_exactly_those_concepts(client, clock, concept_ids):
    response = choose(client, module_of(concept_ids), [concept_ids[2], concept_ids[0]])

    assert response.status_code == 201
    saved = response.get_json()["plan"]
    assert saved["situation"] == "chosen"
    assert [lesson["concept_id"] for lesson in saved["lessons"]] == [
        concept_ids[0],  # in module order
        concept_ids[2],
    ]
    assert [lesson["reason"] for lesson in saved["lessons"]] == ["new", "new"]


def test_a_chosen_concept_not_yet_due_is_practice(client, clock, concept_ids):
    remember(client, concept_ids[0], due_in_days=2)
    remember(client, concept_ids[1], due_in_days=0)

    lessons = choose(client, module_of(concept_ids), concept_ids[:2]).get_json()["plan"]["lessons"]

    assert [lesson["reason"] for lesson in lessons] == ["practice", "review"]
    assert lessons[0]["lino_line"] in [line.format(title="Stacks") for line in LINES["practice"]]


def test_practice_never_moves_a_concept_up(client, grader, clock, concept_ids):
    remember(client, concept_ids[0], due_in_days=2)  # step 1, due in 2 days
    grader.correct = 3
    session_id = choose(client, module_of(concept_ids), [concept_ids[0]]).get_json()["id"]
    teach(client, session_id, concept_ids[0])

    finish(client, session_id)

    memory = db.session.scalar(db.select(ConceptProgress))
    assert (memory.step, str(memory.next_review_on)) == (1, "2026-12-01")  # timer restarted


@pytest.mark.parametrize(
    "choice",
    [[], "1", [True], [999], "seven", "duplicates", "unticked"],
)
def test_a_bad_choice_is_refused(client, clock, concept_ids, choice):
    if choice == "seven":
        choice = concept_ids + concept_ids[:3]
    elif choice == "duplicates":
        choice = [concept_ids[0], concept_ids[0]]
    elif choice == "unticked":
        db.session.get(Concept, concept_ids[1]).included = False
        db.session.commit()
        choice = [concept_ids[1]]

    response = choose(client, module_of(concept_ids), choice)

    assert response.status_code == 400
    assert response.get_json()["error_code"] == "BAD_CHOICE"
    assert db.session.scalars(db.select(TeachingSession)).all() == []


def test_choosing_from_a_module_not_in_the_pool(client, clock, concept_ids):
    library_module = big_module(client, 2)

    response = choose(client, library_module.id, [library_module.concepts[0].id])

    assert response.status_code == 400
    assert response.get_json()["error_code"] == "NOT_IN_POOL"


def test_choosing_from_another_students_module(app, client, clock, concept_ids):
    other = sign_up_and_in(app, "other")

    assert choose(other, module_of(concept_ids), concept_ids[:1]).status_code == 404
    assert choose(client, "1", concept_ids[:1]).status_code == 404
