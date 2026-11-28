"""Tests for accounts: sign up, sign in, sign out, and the signed-in account (DEC-029, step 5.1)."""

import pytest
from conftest import TEST_PASSWORD
from werkzeug.security import check_password_hash

from bybe.extensions import db
from bybe.models import User

SIGNUP = "/api/auth/signup"
LOGIN = "/api/auth/login"
LOGOUT = "/api/auth/logout"
ME = "/api/me"


def sign_up(client, **changes):
    body = {"username": "Ana_Reyes", "password": "a long passphrase", **changes}
    return client.post(SIGNUP, json=body)


# ---------------------------------------------------------------- signing up


def test_signing_up_creates_the_account_and_signs_in(anonymous_client):
    response = sign_up(anonymous_client, lino_name="Quacky", lino_color="blue")

    assert response.status_code == 201
    account = response.get_json()
    assert account["username"] == "ana_reyes"  # usernames are stored in lowercase
    assert account["lino"] == {"name": "Quacky", "color": "blue"}
    assert anonymous_client.get(ME).get_json() == account  # already signed in


def test_lino_gets_a_default_name_and_colour(anonymous_client):
    account = sign_up(anonymous_client).get_json()

    assert account["lino"] == {"name": "Lino", "color": "yellow"}


def test_the_password_is_stored_only_as_a_hash_and_never_returned(anonymous_client):
    response = sign_up(anonymous_client)

    user = db.session.scalar(db.select(User))
    assert user.password_hash != "a long passphrase"
    assert check_password_hash(user.password_hash, "a long passphrase")
    assert "password" not in response.get_data(as_text=True)


@pytest.mark.parametrize(
    "changes, field",
    [
        ({"username": "ab"}, "username"),
        ({"username": "has space"}, "username"),
        ({"username": "x" * 31}, "username"),
        ({"username": None}, "username"),
        ({"password": "short"}, "password"),
        ({"password": "p" * 129}, "password"),
        ({"lino_name": "   "}, "lino_name"),
        ({"lino_name": "n" * 21}, "lino_name"),
        ({"lino_color": "purple"}, "lino_color"),
    ],
    ids=[
        "username-too-short",
        "username-with-space",
        "username-too-long",
        "no-username",
        "password-too-short",
        "password-too-long",
        "empty-duck-name",
        "duck-name-too-long",
        "unknown-colour",
    ],
)
def test_rejects_signups_in_the_wrong_shape(anonymous_client, changes, field):
    response = sign_up(anonymous_client, **changes)

    assert response.status_code == 400
    assert field in response.get_json()["errors"]
    assert db.session.scalars(db.select(User)).all() == []


def test_a_username_can_only_be_used_once_whatever_the_capitalisation(app, anonymous_client):
    sign_up(anonymous_client)

    response = sign_up(app.test_client(), username="ANA_REYES")

    assert response.status_code == 409
    assert "taken" in response.get_json()["errors"]["username"]


# ---------------------------------------------------------------- signing in and out


def test_signing_in_with_the_right_password(client, anonymous_client):
    response = anonymous_client.post(LOGIN, json={"username": "TESTER", "password": TEST_PASSWORD})

    assert response.status_code == 200
    assert response.get_json()["username"] == "tester"
    assert anonymous_client.get(ME).status_code == 200


@pytest.mark.parametrize(
    "username, password",
    [("tester", "wrong password"), ("nobody_here", TEST_PASSWORD), (None, None)],
    ids=["wrong-password", "unknown-username", "nothing-sent"],
)
def test_wrong_logins_get_the_same_reply(client, anonymous_client, username, password):
    response = anonymous_client.post(LOGIN, json={"username": username, "password": password})

    assert response.status_code == 401
    assert response.get_json() == {
        "error_code": "WRONG_LOGIN",
        "error": "That username and password don't match.",
    }  # the same whether or not the username exists
    assert anonymous_client.get(ME).status_code == 401


def test_signing_out(client):
    assert client.post(LOGOUT).get_json() == {"signed_in": False}

    assert client.get(ME).status_code == 401


def test_the_session_cookie_is_not_sent_from_other_sites(anonymous_client):
    response = sign_up(anonymous_client)

    cookies = response.headers.getlist("Set-Cookie")
    assert cookies
    assert all("SameSite=Lax" in cookie for cookie in cookies)
    assert all("HttpOnly" in cookie for cookie in cookies)


# ---------------------------------------------------------------- the signed-in account


def test_me_needs_a_signed_in_student(anonymous_client):
    response = anonymous_client.get(ME)

    assert response.status_code == 401
    assert response.get_json() == {"error_code": "NOT_SIGNED_IN", "error": "Please sign in first."}


def test_changing_the_ducks_name_and_colour(client):
    response = client.patch(ME, json={"lino_name": "  Sir Quacks  ", "lino_color": "pink"})

    assert response.status_code == 200
    assert response.get_json()["lino"] == {"name": "Sir Quacks", "color": "pink"}


def test_changing_only_the_colour_keeps_the_name(client):
    client.patch(ME, json={"lino_name": "Waddles"})

    assert client.patch(ME, json={"lino_color": "grey"}).get_json()["lino"] == {
        "name": "Waddles",
        "color": "grey",
    }


def test_rejects_a_bad_duck_change(client):
    response = client.patch(ME, json={"lino_color": "gold"})

    assert response.status_code == 400
    assert "lino_color" in response.get_json()["errors"]
    assert client.get(ME).get_json()["lino"]["color"] == "yellow"


# ---------------------------------------------------------------- JSON-only writes


@pytest.mark.parametrize(
    "path",
    [SIGNUP, LOGIN, "/api/modules", "/api/sessions"],
    ids=["signup", "login", "modules", "sessions"],
)
def test_write_requests_must_be_json(client, path):
    response = client.post(path, data={"username": "tester"})  # a plain HTML form

    assert response.status_code == 415
    assert response.get_json()["error_code"] == "JSON_REQUIRED"


def test_file_uploads_are_still_allowed_on_the_upload_endpoints(client):
    response = client.post(
        "/api/modules/extract", data={"other": "field"}, content_type="multipart/form-data"
    )

    assert response.status_code != 415  # reaches the endpoint (which then wants a file or text)
