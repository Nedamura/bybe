"""The browser pages (Phase 7 step 7.1, DEC-033): pages load, signed-out visitors are sent to sign
in, the API keeps answering with JSON, and a missing TypeScript build is pointed out."""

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


def test_sign_in_page_loads_for_anyone(anonymous_client):
    response = anonymous_client.get("/login")

    assert response.status_code == 200
    assert "<title>Sign in · Bybe</title>" in response.get_data(as_text=True)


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
