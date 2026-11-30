"""The browser pages (Phase 7, DEC-033): pages load, signed-out visitors are sent to sign in (and
signed-in students past the account pages), the API keeps answering with JSON, and a missing
TypeScript build is pointed out."""

import pytest

from bybe.routes.pages import safe_next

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
                 "data-next-up", "data-mastery", "data-page-problem"):
        assert hook in page
    assert "Hi, tester!" in page


@pytest.mark.parametrize(
    ("path", "step"), [("/teach", "7.5"), ("/library", "7.4"), ("/profile", "7.9")]
)
def test_pages_built_later_are_already_in_the_frame(client, path, step):
    response = client.get(path)

    assert response.status_code == 200
    page = response.get_data(as_text=True)
    assert f'class="nav-item nav-item--active" href="{path}"' in page
    assert f"built in step {step}" in page
    assert '<script type="module" src="/static/js/app_frame_only.js">' in page


@pytest.mark.parametrize("path", ["/teach", "/library", "/profile"])
def test_pages_built_later_need_an_account(anonymous_client, path):
    response = anonymous_client.get(path)

    assert response.status_code == 302
    assert response.headers["Location"] == f"/login?next={path}"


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
