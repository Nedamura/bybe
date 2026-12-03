"""The browser pages (Phase 7, DEC-033): pages load, signed-out visitors are sent to sign in (and
signed-in students past the account pages), the API keeps answering with JSON, and a missing
TypeScript build is pointed out."""

import json
import re
from datetime import datetime, time, timedelta

import pytest
from markupsafe import escape
from conftest import TEST_PASSWORD, put_in_pool, sign_up_and_in

from bybe.extensions import db
from bybe.importing.subject_areas import SUBJECT_AREAS
from bybe.models import (
    Concept,
    ConceptProgress,
    StudyModule,
    TeachingAttempt,
    TeachingSession,
    Title,
    utc_now,
)
from bybe.progress.rules import manila_day
from bybe.routes.pages import counts_text, safe_next

DEV_NOTICE = "The page scripts haven't been built yet"


def test_home_sends_signed_out_visitors_to_sign_in(anonymous_client):
    response = anonymous_client.get("/")

    assert response.status_code == 302
    assert response.headers["Location"] == "/login?next=/"


def test_home_loads_for_a_signed_in_student(client):
    response = client.get("/")

    assert response.status_code == 200
    page = response.get_data(as_text=True)
    assert '<script type="module" src="/static/js/home.js">' in page
    assert 'href="/static/css/bybe.css"' in page


def test_log_in_page_loads_for_signed_out_visitors(anonymous_client):
    response = anonymous_client.get("/login")

    assert response.status_code == 200
    page = response.get_data(as_text=True)
    assert "<title>Log in · Bybe</title>" in page
    assert 'autocomplete="current-password"' in page
    assert '<script type="module" src="/static/js/login.js">' in page
    assert 'href="/signup"' in page


def test_sign_up_page_loads_for_signed_out_visitors(anonymous_client):
    response = anonymous_client.get("/signup")

    assert response.status_code == 200
    page = response.get_data(as_text=True)
    assert "<title>Create an account · Bybe</title>" in page
    assert 'autocomplete="new-password"' in page
    assert "3–30 letters, numbers, or underscores." in page
    assert '<script type="module" src="/static/js/signup.js">' in page
    assert 'href="/login"' in page


def test_home_has_a_sign_out_button(client):
    assert "data-sign-out" in client.get("/").get_data(as_text=True)


def test_home_is_inside_the_app_frame(client):
    page = client.get("/").get_data(as_text=True)

    for href in ('href="/"', 'href="/teach"', 'href="/library"', 'href="/profile"'):
        assert href in page
    assert page.count('aria-current="page"') == 1
    assert 'class="nav-item nav-item--active" href="/"' in page
    assert '<p class="sidebar__username">tester</p>' in page
    assert "data-pool-list" in page
    assert '<a class="skip-link" href="#main">' in page


def test_home_has_the_pieces_its_script_fills_in(client):
    page = client.get("/").get_data(as_text=True)

    for hook in ("data-lino-image", "data-lino-line", "data-stats", "data-actions",
                 "data-next-up", "data-page-problem"):
        assert hook in page
    assert 'id="greeting"' in page  # a random greeting (test_home_greets_with_a_random_line)


def greeting_of(page):
    start = page.index('id="greeting"')
    return page[page.index(">", start) + 1 : page.index("</h1>", start)]


def test_home_fades_in_only_the_first_time_in_a_visit(client):
    first = client.get("/").get_data(as_text=True)
    again = client.get("/").get_data(as_text=True)

    assert 'class="home home--intro"' in first
    assert 'class="home"' in again and "home--intro" not in again

    # Signing in again is a new visit
    client.post("/api/auth/logout")
    client.post("/api/auth/login", json={"username": "tester", "password": TEST_PASSWORD})
    assert "home--intro" in client.get("/").get_data(as_text=True)


def test_home_greets_with_a_random_line_never_twice_in_a_row(client):
    client.user.lino_name = "Boisonius"
    db.session.commit()

    greetings = [greeting_of(client.get("/").get_data(as_text=True)) for _ in range(12)]

    assert all(a != b for a, b in zip(greetings, greetings[1:]))
    assert len(set(greetings)) > 2
    allowed = {
        "Hi, tester!", "Welcome back, tester!", "Hey there, tester!", "Good morning, tester!",
        "Good afternoon, tester!", "Good evening, tester!", "Good to see you!", "Ready to teach?",
        "Quack! You&#39;re back!", "Boisonius missed you!", "Let&#39;s learn something!",
        "Hello again!",
    }
    assert set(greetings) <= allowed


def test_the_time_of_day_greeting_follows_the_hour():
    from bybe.routes.pages import GREETINGS, pick_greeting

    timed = GREETINGS.index("{time_of_day}, {name}!")
    others = [n for n in range(len(GREETINGS)) if n != timed]

    def greet(hour):
        # The pick is random: pick until the time-of-day greeting comes up
        for _ in range(200):
            number, text = pick_greeting("ana", "Lino", hour, last=others[0])
            if number == timed:
                return text
        raise AssertionError("the time-of-day greeting never came up")

    assert greet(8) == "Good morning, ana!"
    assert greet(14) == "Good afternoon, ana!"
    assert greet(20) == "Good evening, ana!"


def pool_module(user, title, concept_titles):
    """A module with ticked concepts, in the student's Active Pool."""
    module = StudyModule(user_id=user.id, title=title, content="Sample notes.")
    for position, concept_title in enumerate(concept_titles):
        module.concepts.append(Concept(position=position, title=concept_title, content="Notes."))
    db.session.add(module)
    db.session.commit()
    put_in_pool(module)
    return module


def test_sidebar_arrives_with_the_active_pool_filled_in(client):
    module = pool_module(client.user, "Databases 101", ["Primary keys", "Foreign keys"])

    page = client.get("/").get_data(as_text=True)

    sidebar = page.split('<aside class="sidebar">')[1].split("</aside>")[0]
    assert "Loading" not in sidebar
    # Coloured by its subject area (2026-12-02); this module has the default, General Computing
    assert f'<a class="pool-item" href="/library/{module.id}" data-area="general-computing">' in page
    assert '<span class="pool-item__title">Databases 101</span>' in page
    assert '<span class="pool-item__counts">2 new</span>' in page
    assert 'data-pool-count' in page and ">1 / 3<" in page
    assert page.count("pool-slot--add") == 1
    assert page.count(">Empty slot<") == 1


def test_sidebar_shows_three_free_places_for_an_empty_pool(client):
    page = client.get("/library").get_data(as_text=True)

    assert ">0 / 3<" in page
    assert page.count("pool-slot--add") == 1
    assert page.count(">Empty slot<") == 2


def test_sidebar_shows_module_titles_as_text_not_html(client):
    pool_module(client.user, "<b>Joins</b> & Keys", ["Inner joins"])

    page = client.get("/").get_data(as_text=True)

    assert "&lt;b&gt;Joins&lt;/b&gt; &amp; Keys" in page
    assert "<b>Joins</b>" not in page


@pytest.mark.parametrize(
    ("counts", "text"),
    [
        ({"needs_fixing": 1, "due": 3, "new": 5}, "1 to fix · 3 due · 5 new"),
        ({"needs_fixing": 0, "due": 2, "new": 5}, "2 due · 5 new"),
        ({"needs_fixing": 1, "due": 0, "new": 0}, "1 to fix"),
        ({"needs_fixing": 0, "due": 0, "new": 0}, "Nothing due today"),
    ],
)
def test_pool_counts_leave_out_the_zeros(counts, text):
    assert counts_text(counts) == text


def test_pages_fetch_links_early_but_never_run_them(anonymous_client):
    page = anonymous_client.get("/login").get_data(as_text=True)

    assert '<script type="speculationrules">' in page
    assert '"prefetch"' in page
    assert "prerender" not in page.split('<script type="speculationrules">')[1].split("</script>")[0]


def test_stylesheet_fades_between_pages_and_keeps_the_sidebar_still(anonymous_client):
    response = anonymous_client.get("/static/css/bybe.css")
    css = response.get_data(as_text=True)
    response.close()

    assert "@view-transition {\n  navigation: auto;" in css.replace("\r\n", "\n")
    assert "view-transition-name: sidebar;" in css
    assert "prefers-reduced-motion: reduce" in css


@pytest.mark.parametrize(
    "path",
    [
        "/teach",
        "/teach/choose",
        "/teach/choose/1",
        "/session/1",
        "/library",
        "/library/import",
        "/library/1",
        "/profile",
    ],
)
def test_app_pages_need_an_account(anonymous_client, path):
    response = anonymous_client.get(path)

    assert response.status_code == 302
    assert response.headers["Location"] == f"/login?next={path}"


# ---------------------------------------------------------------- Library (step 7.4)


def test_library_page_loads_with_the_subject_areas(client):
    response = client.get("/library")

    assert response.status_code == 200
    page = response.get_data(as_text=True)
    assert 'class="nav-item nav-item--active" href="/library"' in page
    assert '<script type="module" src="/static/js/library.js">' in page
    assert 'href="/library/import"' in page
    assert "data-module-list" in page and "data-pool-dialog" in page
    areas = page.split('<script type="application/json" id="subject-areas">')[1].split("</script>")[0]
    assert json.loads(areas) == list(SUBJECT_AREAS)


def test_import_page_loads_with_its_four_stages(client):
    response = client.get("/library/import")

    assert response.status_code == 200
    page = response.get_data(as_text=True)
    for stage in ("choose", "checking", "problem", "review"):
        assert f'data-stage="{stage}"' in page
    assert 'accept="application/pdf,.pdf"' in page
    assert "Up to 5 MB and 100 pages<br>100–10,000 words" in page  # the limits, on two lines
    assert page.count("<option value=") == len(SUBJECT_AREAS)
    assert '<script type="module" src="/static/js/import.js">' in page


def test_module_details_page_shows_the_students_module(client):
    module = pool_module(client.user, "Databases 101", ["Primary keys"])
    module.subject_area = "Databases"
    db.session.commit()

    response = client.get(f"/library/{module.id}")

    assert response.status_code == 200
    page = response.get_data(as_text=True)
    assert "<title>Databases 101 · Bybe</title>" in page
    assert f'data-module-id="{module.id}"' in page
    assert '<option value="Databases" selected>Databases</option>' in page
    assert "Remove this module from Studying Now to change its concepts." in page
    assert "Saved to your Library" not in page
    assert '<script type="module" src="/static/js/module.js">' in page


def test_module_details_page_says_when_a_module_was_just_saved(client):
    module = pool_module(client.user, "Databases 101", ["Primary keys"])

    page = client.get(f"/library/{module.id}?saved=1").get_data(as_text=True)

    assert "Saved to your Library" in page


def test_module_details_page_escapes_the_title(client):
    module = pool_module(client.user, "<b>Joins</b>", ["Inner joins"])

    page = client.get(f"/library/{module.id}").get_data(as_text=True)

    assert "<b>Joins</b>" not in page
    assert "&lt;b&gt;Joins&lt;/b&gt;" in page


def test_another_students_module_page_is_not_found(app, client):
    other = sign_up_and_in(app, "someone_else")
    module = pool_module(other.user, "Their notes", ["Secrets"])

    assert client.get(f"/library/{module.id}").status_code == 404
    assert client.get("/library/9999").status_code == 404


@pytest.mark.parametrize(
    "path",
    [
        "/static/lino/egg.svg",
        "/static/lino/happy.svg",
        "/static/lino/curious.svg",
        "/static/lino/thinking.svg",
        "/static/lino/confused.svg",
        "/static/lino/sleepy.svg",
        "/static/icons/home.svg",
        "/static/icons/teach.svg",
        "/static/icons/library.svg",
        "/static/icons/profile.svg",
        "/static/icons/folder.svg",
        "/static/icons/arrow-right.svg",
    ],
)
def test_lino_and_icons_are_served(anonymous_client, path):
    response = anonymous_client.get(path)

    assert response.status_code == 200
    assert response.get_data(as_text=True).lstrip().startswith("<svg")
    response.close()


@pytest.mark.parametrize("path", ["/login", "/signup"])
def test_signed_in_students_skip_the_account_pages(client, path):
    response = client.get(path)

    assert response.status_code == 302
    assert response.headers["Location"] == "/"


def test_log_in_page_sends_a_signed_in_student_on_to_next(client):
    response = client.get("/login?next=/library")

    assert response.headers["Location"] == "/library"


@pytest.mark.parametrize(
    "next_page",
    [
        "https://evil.example/",
        "//evil.example/",
        "/\\evil.example",
        "evil.example",
        "javascript:alert(1)",
        "/ok\nSet-Cookie: x",
        "",
        None,
    ],
)
def test_safe_next_refuses_anything_but_a_path_on_bybe(next_page):
    assert safe_next(next_page) == "/"


@pytest.mark.parametrize("next_page", ["/", "/library", "/session/12?lesson=2"])
def test_safe_next_keeps_paths_on_bybe(next_page):
    assert safe_next(next_page) == next_page


def test_log_in_page_never_sends_a_signed_in_student_off_site(client):
    response = client.get("/login?next=//evil.example/")

    assert response.headers["Location"] == "/"


def test_signing_out_then_opening_home_asks_to_sign_in_again(client):
    assert client.post("/api/auth/logout").status_code == 200

    response = client.get("/")

    assert response.status_code == 302
    assert response.headers["Location"] == "/login?next=/"


def test_the_api_still_answers_signed_out_requests_with_json(anonymous_client):
    response = anonymous_client.get("/api/me")

    assert response.status_code == 401
    assert response.get_json() == {
        "error_code": "NOT_SIGNED_IN",
        "error": "Please sign in first.",
    }


def test_shared_stylesheet_is_served(anonymous_client):
    response = anonymous_client.get("/static/css/bybe.css")

    assert response.status_code == 200
    assert "--bybe-action: #f5c85c" in response.get_data(as_text=True)
    response.close()


def test_pages_point_out_a_missing_typescript_build(app, anonymous_client, tmp_path):
    app.static_folder = str(tmp_path)  # a static folder with no compiled scripts in it

    page = anonymous_client.get("/login").get_data(as_text=True)

    assert DEV_NOTICE in page


def test_pages_show_no_notice_once_the_typescript_is_built(app, anonymous_client, tmp_path):
    (tmp_path / "js").mkdir()
    (tmp_path / "js" / "api.js").write_text("// compiled", encoding="utf-8")
    app.static_folder = str(tmp_path)

    page = anonymous_client.get("/login").get_data(as_text=True)

    assert DEV_NOTICE not in page


# ---------------------------------------------------------------- Teach (step 7.5)


def test_teach_page_loads_in_the_frame(client):
    page = client.get("/teach").get_data(as_text=True)

    assert 'class="nav-item nav-item--active" href="/teach"' in page
    assert "What shall we teach <em>Lino</em> today?" in page
    assert "data-module-cards" in page  # a card per Studying Now module (DEC-037)
    assert '<script type="module" src="/static/js/teach.js">' in page


def test_choose_pages_are_focused_pages_without_the_sidebar(client):
    module = pool_module(client.user, "Databases 101", ["Primary keys"])

    step_1 = client.get("/teach/choose").get_data(as_text=True)
    step_2 = client.get(f"/teach/choose/{module.id}").get_data(as_text=True)

    for page in (step_1, step_2):
        assert '<aside class="sidebar">' not in page
        assert 'class="back-button"' in page
    assert "Step 1 of 2" in step_1 and 'href="/teach"' in step_1
    assert "Step 2 of 2" in step_2 and 'href="/teach/choose"' in step_2
    assert f'data-module-id="{module.id}"' in step_2
    # One concept per session (DEC-044)
    assert 'data-max="1"' in step_2 and "Choose the concept to teach" in step_2


def test_choose_page_of_another_students_module_is_not_found(app, client):
    other = sign_up_and_in(app, "someone_else")
    module = pool_module(other.user, "Their notes", ["Secrets"])

    assert client.get(f"/teach/choose/{module.id}").status_code == 404


def start_session(client):
    response = client.post("/api/sessions")
    assert response.status_code == 201
    return response.get_json()


def test_session_page_shows_the_saved_plan(client, app):
    app.config["PLAN_MAX_LESSONS"] = 3  # a plan with several lessons (sessions from before DEC-044)
    pool_module(client.user, "Databases 101", ["Primary keys", "<b>Foreign</b> keys"])
    started = start_session(client)

    page = client.get(f"/session/{started['id']}").get_data(as_text=True)

    assert '<aside class="sidebar">' not in page
    assert "2 lessons" in page
    assert '<span class="lesson-plan__title">Primary keys</span>' in page
    assert "&lt;b&gt;Foreign&lt;/b&gt; keys" in page and "<b>Foreign</b>" not in page
    assert page.count('<span class="tag tag--new">New</span>') == 2
    for lesson in started["plan"]["lessons"]:
        assert str(escape(lesson["lino_line"])) in page  # as Flask writes it into the page
    assert str(escape(started["plan"]["lino_line"])) in page


def test_session_page_tags_a_wrong_idea_as_needs_fixing(client):
    pool_module(client.user, "Databases 101", ["Primary keys"])
    started = start_session(client)
    started["plan"]["lessons"][0].update(reason="review", needs_fixing=True)
    session = db.session.get(TeachingSession, started["id"])
    session.plan = started["plan"]
    db.session.commit()

    page = client.get(f"/session/{started['id']}").get_data(as_text=True)

    assert '<span class="tag tag--fix">Needs fixing</span>' in page


def test_another_students_session_page_is_not_found(app, client):
    other = sign_up_and_in(app, "someone_else")
    pool_module(other.user, "Their notes", ["Secrets"])
    theirs = start_session(other)

    assert client.get(f"/session/{theirs['id']}").status_code == 404
    assert client.get("/session/9999").status_code == 404


# ---------------------------------------------------------------- the teaching chat (step 7.7)


def taught(session_id, concept):
    """Save a message about a concept in a session, as if the student had taught it."""
    db.session.add(
        TeachingAttempt(
            teaching_session_id=session_id,
            concept=concept,
            lesson_type="feynman",
            explanation="Rows get a unique name tag.",
            lino_reaction="A name tag! Can two rows share one?",
            needs={},
        )
    )
    db.session.commit()


def test_session_page_has_the_teaching_frame_and_its_limits(client):
    pool_module(client.user, "Databases 101", ["Primary keys"])
    started = start_session(client)

    page = client.get(f"/session/{started['id']}").get_data(as_text=True)

    for stage in ("plan", "teach", "finishing"):
        assert f'data-stage="{stage}"' in page
    for setting in ('data-min-words="5"', 'data-reply-min-words="3"',
                    'data-max-words="600"', 'data-max-messages="4"'):
        assert setting in page
    assert "data-lesson-area" in page and "data-chat" in page and "data-nap" in page
    assert "Lino is taking a nap" in page
    # One concept per session (DEC-044)
    assert "Begin the lesson" in page and "Today&#39;s lesson<" in page
    assert 'role="progressbar"' in page  # the bar of Lino's understanding
    assert '<script type="module" src="/static/js/session.js">' in page


def test_a_started_session_offers_to_continue(client):
    module = pool_module(client.user, "Databases 101", ["Primary keys"])
    started = start_session(client)
    taught(started["id"], module.concepts[0])

    page = client.get(f"/session/{started['id']}").get_data(as_text=True)

    assert "Continue teaching" in page
    assert "Begin the" not in page


def test_a_finished_session_has_no_teaching(client):
    module = pool_module(client.user, "Databases 101", ["Primary keys"])
    started = start_session(client)
    taught(started["id"], module.concepts[0])
    db.session.get(TeachingSession, started["id"]).finished_at = utc_now()
    db.session.commit()

    page = client.get(f"/session/{started['id']}").get_data(as_text=True)

    assert "data-begin" not in page
    assert "session.js" not in page
    assert '<script type="module" src="/static/js/results.js">' in page


# ---------------------------------------------------------------- seatwork and results (step 7.8)

STACK_NOTES = (
    "A stack is a collection where the last item added is the first one removed. "
    "Push adds an item to the top of the stack. Pop removes the item at the top of the stack. "
    "Peek looks at the top item without removing it. Stacks are used for undo features."
)
EXPLANATION = (
    "A stack is like a pile of plates in the cafeteria. You push a new plate onto the top of "
    "the pile, and when you pop, you take the plate from the bottom of the pile first."
)


class PlatesGrader:
    """Grades like Gemini would for EXPLANATION: the pop question wrong (Lino believes the plate
    comes from the bottom), the push question correct, the rest not taught."""

    def grade(self, concepts):
        from bybe.ai.gemini_seatwork import GradeAnswer, Verdict

        verdicts = []
        for concept in concepts:
            for question_id, _, answer_quote in concept.questions:
                if answer_quote.startswith("Pop"):
                    quote = "when you pop, you take the plate from the bottom of the pile first"
                    verdict = Verdict(question_id=question_id, verdict="wrong",
                                      student_quote=quote, lino_answer="From the bottom!")
                elif answer_quote.startswith("Push"):
                    quote = "You push a new plate onto the top of the pile"
                    verdict = Verdict(question_id=question_id, verdict="correct",
                                      student_quote=quote, lino_answer="On the top!")
                else:
                    verdict = Verdict(question_id=question_id, verdict="not_taught",
                                      student_quote="", lino_answer="")
                verdicts.append(verdict)
        return GradeAnswer(verdicts=verdicts, lino_summary="I learned about plates!")


@pytest.fixture
def fake_lino(app):
    """The fake Gemini helpers from the session tests (Lino believes a wrong idea about pop),
    with a grader that marks some answers right and the pop one wrong."""
    from test_sessions import FakeListener, FakeQuestionWriter

    from bybe.lessons.teaching import LessonServices

    app.extensions["lesson_services"] = LessonServices(
        FakeListener(), FakeQuestionWriter(), PlatesGrader()
    )


def finished_session(client):
    """Teach one concept through the API and finish, as a student would. Returns the session."""
    module = StudyModule(user_id=client.user.id, title="Data structures", content=STACK_NOTES)
    module.concepts.append(Concept(position=1, title="Stacks", content=STACK_NOTES))
    db.session.add(module)
    db.session.commit()
    put_in_pool(module)
    started = start_session(client)
    lesson = {"concept_id": module.concepts[0].id, "explanation": EXPLANATION}
    assert client.post(f"/api/sessions/{started['id']}/lessons", json=lesson).status_code == 201
    finished = client.post(f"/api/sessions/{started['id']}/finish")
    assert finished.status_code == 200
    return finished.get_json()


def test_results_page_has_the_reveal_moments_and_report(client, fake_lino):
    finished = finished_session(client)

    page = client.get(f"/session/{finished['id']}").get_data(as_text=True)

    for stage in ("reveal", "moments", "report"):
        assert f'data-stage="{stage}"' in page
    items = [item for concept in finished["results"]["concepts"] for item in concept["seatwork"]]
    assert page.count("data-answer>") == len(items) > 0
    for item in items:
        assert str(escape(item["question"])) in page
    # Lino's line is a written, playful one (not Gemini's summary); this session has a mix-up
    from bybe.routes.pages import MIXED_UP_LINES

    assert any(str(escape(line)) in page for line in MIXED_UP_LINES)
    score = finished["results"]["score"]
    # The Report Card (Figma "SESSION - REAL TEST RESULTS"): Lino's score in the breakdown and
    # as stars, and the session gains as tickets
    assert f'<dd class="report__value--peach">{score["correct"]} / {score["out_of"]}</dd>' in page
    assert f'Lino’s score <span>{score["correct"]} of {score["out_of"]}</span>' in page
    assert page.count("report/star-filled.svg") == score["correct"]
    assert page.count("report/star-empty.svg") == score["out_of"] - score["correct"]
    assert f'+{finished["progress"]["xp"]["awarded"]} XP' in page
    assert 'alt="Report Card"' in page and "Session breakdown" in page


def test_a_wrong_answer_shows_what_the_notes_say(client, fake_lino):
    finished = finished_session(client)
    wrong = [
        item
        for concept in finished["results"]["concepts"]
        for item in concept["seatwork"]
        if item["verdict"] == "wrong"
    ]

    page = client.get(f"/session/{finished['id']}").get_data(as_text=True)

    assert wrong, "the fake grader should mark the wrong idea about pop"
    assert "Your notes say:" in page
    assert str(escape(wrong[0]["notes_quote"])) in page


def test_the_first_session_celebrates_hatching_and_day_1_of_the_streak(client, fake_lino):
    finished = finished_session(client)

    page = client.get(f"/session/{finished['id']}").get_data(as_text=True)

    assert finished["progress"]["streak"]["counted_today"] is True
    assert "Lino hatched!" in page
    assert "Day 1 of your streak" in page
    assert "+1 today" in page
    assert "· ×2 today" in page  # the XP ticket (the full wording shows on hover)
    assert 'title="×2 first session of the day"' in page


def test_a_second_session_the_same_day_has_no_streak_moment(client, fake_lino):
    finished_session(client)
    second = finished_session(client)

    page = client.get(f"/session/{second['id']}").get_data(as_text=True)

    assert second["progress"]["streak"]["counted_today"] is False
    assert "Day 1 of your streak" not in page and "-day streak!" not in page
    assert "Already counted today" in page
    assert "×2" not in page
    assert "Lino hatched!" not in page  # he hatched last time


def test_teach_offers_the_latest_unfinished_session_with_messages(client):
    module = pool_module(client.user, "Databases 101", ["Primary keys"])
    older = start_session(client)
    taught(older["id"], module.concepts[0])
    start_session(client)  # newer, but never taught: not offered

    page = client.get("/teach").get_data(as_text=True)

    assert "Continue your session" in page
    assert f'href="/session/{older["id"]}"' in page
    # The module card for that session says Continue (teach.ts reads these)
    assert f'data-open-session-id="{older["id"]}"' in page
    assert f'data-open-module-id="{module.id}"' in page


def test_teach_offers_nothing_when_no_session_was_taught(client):
    pool_module(client.user, "Databases 101", ["Primary keys"])
    start_session(client)

    page = client.get("/teach").get_data(as_text=True)
    assert "Continue your session" not in page
    assert 'data-open-session-id=""' in page


def test_milestones_come_after_the_report_card(client, fake_lino):
    finished = finished_session(client)

    page = client.get(f"/session/{finished['id']}").get_data(as_text=True)

    report = page.index('data-stage="report"')
    assert report < page.index('data-stage="moments"')  # Figma: Report Card, then milestones
    assert "data-to-moments" in page  # the Report Card's Continue
    assert "Skip the answers" in page
    assert page.index("Lino hatched!") < page.index("Day 1 of your streak")


def test_without_milestones_the_report_card_offers_home_and_another_session(client, fake_lino):
    finished_session(client)
    second = finished_session(client)  # same day: no streak, Lino already hatched

    page = client.get(f"/session/{second['id']}").get_data(as_text=True)

    assert 'data-stage="moments"' not in page
    assert "data-to-moments" not in page
    assert "Back to Home" in page and "Start another session" in page
    # View answers (lighter yellow) on the left, the main action in the middle, Home on the right
    actions = page[page.index('<div class="report__actions">'):]
    assert actions.index("View answers") < actions.index("Start another session") < actions.index("Back to Home")
    assert 'class="button button--light" type="button" data-replay' in actions


def test_the_level_up_screen_shows_the_new_level_and_the_way_to_the_next(client, fake_lino):
    client.user.total_xp = 240  # level 2 starts at 250 XP
    db.session.commit()

    finished = finished_session(client)
    page = client.get(f"/session/{finished['id']}").get_data(as_text=True)

    assert finished["progress"]["level"] == {"before": 1, "after": 2, "leveled_up": True}
    assert "Previously Level 1" in page
    assert "Level 2</p>" in page
    total = finished["progress"]["total_xp"]
    assert f"{total} lifetime XP" in page
    # Level 3 costs 310 XP more (250, then 60 more per level)
    assert f"{total - 250} / 310 XP toward Level 3" in page


def test_the_streak_screen_shows_this_week(client, fake_lino):
    finished = finished_session(client)

    page = client.get(f"/session/{finished['id']}").get_data(as_text=True)

    # Always the whole week, Monday to Sunday, the same as on the Profile: a 1-day streak doesn't
    # stretch one day across the calendar
    assert page.count('<li class="calendar__day') == 7
    assert ">Mon</span>" in page and ">Sun</span>" in page
    assert page.count("calendar__day--studied") == 1
    assert page.count("calendar__day--today") == 1
    assert page.count("milestones/streak-stamp-today.svg") == 1  # today's stamp (Figma)
    assert " · STUDIED TODAY</p>" in page
    assert 'class="odometer milestone__streak-number"' in page  # the red, outlined number


def test_level_up_uses_the_figma_artwork(client, fake_lino):
    client.user.total_xp = 245  # 5 XP short of Level 2: this session levels up
    db.session.commit()
    finished = finished_session(client)

    page = client.get(f"/session/{finished['id']}").get_data(as_text=True)

    assert 'milestones/level-title.svg" width="502" height="154" alt="Level up"' in page
    assert "milestones/level-medallion.svg" in page and "milestones/level-sunburst.svg" in page


def odometer_strips(page):
    """Each digit's (yesterday, today) pair on the streak screen."""
    import re

    pairs = re.findall(
        r'<span class="odometer__strip">\s*<span>(.*?)</span>\s*<span>(.*?)</span>', page
    )
    return [(old.strip(), new.strip()) for old, new in pairs]


def test_the_streak_screen_cheers_and_rolls_from_0_to_1_on_day_one(client, fake_lino):
    finished = finished_session(client)

    page = client.get(f"/session/{finished['id']}").get_data(as_text=True)

    assert "LETSGOOOOOOOOOOO!" in page  # the Figma heading, as written
    assert odometer_strips(page) == [("0", "1")]
    assert 'aria-label="1 day"' in page  # screen readers hear only the final number


def test_the_streak_rolls_both_digits_from_9_to_10(client, fake_lino):
    client.user.streak = 9
    client.user.best_streak = 9
    client.user.last_study_day = manila_day(utc_now()) - timedelta(days=1)
    db.session.commit()

    finished = finished_session(client)
    page = client.get(f"/session/{finished['id']}").get_data(as_text=True)

    assert finished["progress"]["streak"]["days"] == 10
    assert odometer_strips(page) == [("", "1"), ("9", "0")]
    assert 'aria-label="10 days"' in page
    assert "You studied 10 days in a row." in page


# ---------------------------------------------------------------- Profile (step 7.9)


def test_profile_shows_lino_and_the_progress(client):
    client.user.lino_name = "Quackers"
    client.user.lino_color = "blue"
    db.session.commit()

    page = client.get("/profile").get_data(as_text=True)

    assert 'class="nav-item nav-item--active" href="/profile"' in page
    assert '<h2 class="pupil__name" id="lino-name">Quackers</h2>' in page
    assert '<p class="pupil__stage">Egg</p>' in page  # no colour named: there is no choice now
    assert "Finish your first session to hatch him." in page
    assert "--lino-tint: var(--tint-blue)" in page
    assert "Level 1</h2>" in page and "0 / 250 XP toward Level 2" in page
    assert "Kindergarten" in page and "MP to Elementary I" in page
    assert "0 days</h2>" in page and "Best: 0 days" in page
    assert page.count('<li class="week__day') == 7
    assert "Teach Quackers a few concepts to start earning titles" in page  # the duck's own name
    assert '<script type="module" src="/static/js/profile.js">' in page


def test_home_shows_linos_memory_beside_next_up(client):
    client.user.lino_name = "Quackers"
    db.session.commit()
    module = pool_module(client.user, "Databases 101", ["Keys", "Joins", "Views", "Indexes"])
    keys, joins, views, indexes = module.concepts
    today = manila_day(utc_now())

    def remember(concept, step, due_in, wrong=False, set_aside=False):
        db.session.add(ConceptProgress(
            user_id=client.user.id, concept_id=concept.id, step=step,
            next_review_on=today + timedelta(days=due_in), last_graded_on=today,
            times_graded=1, last_correct=1, last_out_of=2,
            open_needs={"wrong_ideas": [{"student_quote": "a", "notes_quote": "b"}] if wrong else []},
            set_aside_on=today if set_aside else None,
        ))

    remember(keys, step=4, due_in=30)  # mastered
    remember(joins, step=0, due_in=0, wrong=True)  # due, and mixed up
    remember(views, step=1, due_in=-2)  # overdue
    remember(indexes, step=0, due_in=-5, wrong=True, set_aside=True)  # set aside: not reviewed
    db.session.commit()

    page = client.get("/").get_data(as_text=True)

    assert "data-next-up" in page  # Next up beside it (filled in by home.ts)
    assert "Quackers&#39;s memory" in page or "Quackers's memory" in page
    assert '<h2 class="memory-card__title" id="mastery-heading">Elementary I</h2>' in page  # 13 MP: 10 + 1 + 1 + 1
    assert "<dt>Learned</dt><dd>4</dd>" in page
    assert "<dt>Mastered</dt><dd>1</dd>" in page
    assert "<dt>Due</dt><dd>2</dd>" in page  # joins and views, not the set-aside one
    assert "<dt>Mixed up</dt><dd>1</dd>" in page  # joins only
    counts = [int(n) for n in re.findall(r'<span class="ladder__count" aria-hidden="true">(\d+)', page)]
    assert counts == [2, 1, 0, 0, 1]  # steps 1, 3, 7, 14, and 30 days
    assert "2 concepts reviewed every 1 day" in page


def test_profile_edit_dialog_has_the_name_only(client):
    page = client.get("/profile").get_data(as_text=True)

    assert 'name="lino_name"' in page and 'maxlength="10"' in page
    assert 'name="lino_color"' not in page  # the colour choice was removed (2026-12-02)


def test_profile_marks_today_in_this_weeks_streak(client):
    client.user.streak = 1
    client.user.best_streak = 4
    client.user.last_study_day = manila_day(utc_now())
    db.session.commit()

    page = client.get("/profile").get_data(as_text=True)

    assert "week__day--studied week__day--streak week__day--today" in page
    assert "1 of 7 days studied" in page
    assert "1 day</h2>" in page and "Best: 4 days" in page


def test_profile_week_keeps_earlier_study_days_fainter(client):
    today = manila_day(utc_now())
    monday = today - timedelta(days=today.weekday())
    if today == monday:
        return  # nothing earlier in the week to show on a Monday
    # A session finished on Monday, then the streak broke; today is a new 1-day streak
    db.session.add(TeachingSession(
        user_id=client.user.id, plan={}, finished_at=datetime.combine(monday, time(4, 0)),
    ))
    client.user.streak = 1
    client.user.last_study_day = today
    db.session.commit()

    page = client.get("/profile").get_data(as_text=True)

    if today - monday >= timedelta(days=2):  # a gap: Monday is not part of today's streak
        assert "week__day--studied week__day--earlier" in page
        assert "2 of 7 days studied" in page


def test_profile_shows_a_rusty_title_with_a_hint(client):
    today = manila_day(utc_now())
    db.session.add(
        Title(
            user_id=client.user.id,
            subject_area="Databases",
            level=0,
            earned_on=today - timedelta(days=20),
            below_since=today - timedelta(days=10),
            rusty_since=today - timedelta(days=3),
        )
    )
    db.session.commit()

    page = client.get("/profile").get_data(as_text=True)

    assert '<p class="certificate__status">Rusty</p>' in page
    assert '<p class="certificate__level">Undergraduate</p>' in page
    assert '<p class="certificate__area">in Databases</p>' in page
    assert "to polish it!" in page


def remember_due(user, concept):
    """Give Lino a memory of a concept that is due for review today."""
    today = manila_day(utc_now())
    db.session.add(
        ConceptProgress(
            user_id=user.id, concept_id=concept.id, step=1, next_review_on=today,
            last_graded_on=today - timedelta(days=3), times_graded=1, last_correct=2,
            last_out_of=3, open_needs={},
        )
    )
    db.session.commit()


def test_the_session_plan_groups_reviews_and_new_concepts(client, app):
    app.config["PLAN_MAX_LESSONS"] = 3  # a plan with several lessons (sessions from before DEC-044)
    module = pool_module(client.user, "Databases 101", ["Primary keys", "Foreign keys"])
    remember_due(client.user, module.concepts[0])
    started = start_session(client)

    page = client.get(f"/session/{started['id']}").get_data(as_text=True)

    assert page.index("Quick reviews") < page.index("Primary keys")
    assert page.index("Primary keys") < page.index("New in Databases 101")
    assert page.index("New in Databases 101") < page.index("Foreign keys")


def test_the_report_card_lists_what_lino_got_mixed_up(client, fake_lino):
    from test_sessions import WRONG_POP

    finished = finished_session(client)  # the fake Lino believes a wrong idea about pop

    page = client.get(f"/session/{finished['id']}").get_data(as_text=True)

    assert "Lino got mixed up" in page
    assert str(escape(WRONG_POP.student_quote)) in page
    assert str(escape(WRONG_POP.notes_quote)) in page
    assert "Lino will bring this back soon so you can set him straight." in page


def test_no_mixed_up_section_when_lino_believes_nothing_wrong(client):
    module = pool_module(client.user, "Databases 101", ["Primary keys"])
    started = start_session(client)
    taught(started["id"], module.concepts[0])
    found = db.session.get(TeachingSession, started["id"])
    found.results = {"concepts": [{"concept_id": module.concepts[0].id, "title": "Primary keys",
                                   "correct": 1, "asked": 1, "out_of": 1, "seatwork": [],
                                   "lino_believes": [], "simplicity": None}],
                     "score": {"correct": 1, "out_of": 1}, "lino_summary": "Thanks!"}
    found.finished_at = utc_now()
    db.session.commit()

    page = client.get(f"/session/{started['id']}").get_data(as_text=True)

    assert "Lino got mixed up" not in page


def test_time_spent_is_shown_as_minutes_and_seconds(app):
    from datetime import datetime

    from bybe.routes.pages import time_spent

    start = datetime(2026, 12, 1, 8, 0, 0)
    session = TeachingSession(created_at=start, finished_at=start + timedelta(minutes=6, seconds=42))
    hours_later = TeachingSession(created_at=start, finished_at=start + timedelta(hours=5))

    assert time_spent(session) == "06:42"
    assert time_spent(hours_later) is None  # left open and finished much later: not meaningful
    assert time_spent(TeachingSession(created_at=start)) is None  # not finished


def test_linos_report_line_is_written_and_fits_the_session():
    from bybe.routes.pages import MIXED_UP_LINES, REPORT_LINES, report_quote

    clean = TeachingSession(id=7, results={"concepts": [{"lino_believes": []}]})
    mixed = TeachingSession(id=7, results={"concepts": [{"lino_believes": [{"student_quote": "x"}]}]})

    assert report_quote(clean) in REPORT_LINES
    assert report_quote(mixed) in MIXED_UP_LINES
    assert report_quote(clean) == report_quote(clean)  # the same each time the page is opened


def test_linos_notes_come_from_what_he_heard(client):
    from bybe.routes.pages import lino_notes

    module = pool_module(client.user, "Data structures", ["Stacks", "Queues"])
    started = start_session(client)
    stacks, queues = module.concepts
    for needs in (
        {"topics": {"push": "explained", "pop": "mentioned"}, "missing_points": ["peek"],
         "unexplained_terms": ["LIFO"]},
        {"topics": {"push": "explained", "pop": "explained"}, "missing_points": [],
         "unexplained_terms": ["lifo", "stack frame"]},
    ):
        db.session.add(TeachingAttempt(teaching_session_id=started["id"], concept=stacks,
                                       lesson_type="feynman", explanation="x",
                                       lino_reaction="y", needs=needs))
    found = db.session.get(TeachingSession, started["id"])
    found.results = {"concepts": [{"concept_id": stacks.id, "title": "Stacks"},
                                  {"concept_id": queues.id, "title": "Queues"}]}
    db.session.commit()

    notes = lino_notes(found)

    assert notes == [{
        "title": "Stacks",
        "taught": ["push", "pop"],  # the latest topic guide covers the whole conversation
        "wondering": [],  # the latest message: peek was covered by then
        "words": ["LIFO", "stack frame"],  # from every message, without repeats
    }]  # Queues was never taught: no notes


def test_the_ducks_own_name_is_used_across_the_app(client):
    client.user.lino_name = "Boisonius"
    db.session.commit()
    pool_module(client.user, "Databases 101", ["Primary keys"])
    started = start_session(client)

    teach = client.get("/teach").get_data(as_text=True)
    session = client.get(f"/session/{started['id']}").get_data(as_text=True)

    assert 'data-duck-name="Boisonius"' in teach  # for the page scripts (dom.ts lino())
    assert "What shall we teach <em>Boisonius</em> today?" in teach
    assert "Boisonius is taking a nap" in session and "Boisonius gets it!" in session
    assert "Lino" not in teach.replace("lino", "")  # no "Lino" left in what the student sees

    # home.ts writes the name into the first [data-lino-name] it finds; if <body> carried that
    # marker too, the whole Home page would be replaced by the name
    home = client.get("/").get_data(as_text=True)
    assert home.count("data-lino-name") == 1
    assert '<p class="iris__name" data-lino-name>Boisonius</p>' in home


def test_server_messages_use_the_ducks_name(client):
    client.user.lino_name = "Boisonius"
    db.session.commit()
    started = start_session(client)

    response = client.post(f"/api/sessions/{started['id']}/finish")

    assert response.get_json()["error"] == "Teach Boisonius at least one concept before finishing."


# ---------------------------------------------------------------- points moments (DEC-042 item 6)


def test_each_concept_keeps_its_mastery_points_before_and_after_grading(client, fake_lino):
    finished = finished_session(client)

    (concept,) = finished["results"]["concepts"]
    # A first-time concept: no points before; Lino believes a wrong idea, so it starts on the
    # ladder's first step (1 MP)
    assert concept["mastery_points"] == {"before": 0, "after": 1}


def test_the_report_card_shows_each_concepts_mastery_points(client, fake_lino):
    finished = finished_session(client)

    page = client.get(f"/session/{finished['id']}").get_data(as_text=True)

    assert '<dd class="report__mp" title="Mastery Points for Stacks">+1 MP</dd>' in page


def test_the_session_page_knows_the_teaching_xp_for_its_moments(client):
    pool_module(client.user, "Databases 101", ["Primary keys"])
    started = start_session(client)

    page = client.get(f"/session/{started['id']}").get_data(as_text=True)

    assert 'data-xp-per-lesson="10"' in page and 'data-xp-lessons-counted="3"' in page
