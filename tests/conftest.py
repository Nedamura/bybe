import os
from pathlib import Path
from types import SimpleNamespace

import pytest
from dotenv import dotenv_values
from flask import g
from sqlalchemy.engine import make_url

from bybe import create_app
from bybe.accounts import hash_password
from bybe.ai import gemini_client
from bybe.config import TestingConfig
from bybe.extensions import db
from bybe.models import PoolModule, User

PROJECT_ROOT = Path(__file__).resolve().parent.parent
TEST_PASSWORD = "correct horse battery"


def forget_signed_in_student():
    """Tests share one app context, so clear Flask-Login's cached student before each request,
    as a real server does by starting every request fresh."""
    g.pop("_login_user", None)


@pytest.fixture
def app():
    app = create_app(TestingConfig)
    app.before_request(forget_signed_in_student)

    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def signed_in_client(app):
    """Make a test client signed in as a new student. The account is on client.user."""

    def make(username="tester"):
        return sign_up_and_in(app, username)

    return make


@pytest.fixture
def client(signed_in_client):
    """A test client signed in as the student "tester" (module and session endpoints need one)."""
    return signed_in_client("tester")


@pytest.fixture
def anonymous_client(app):
    """A test client that is not signed in."""
    return app.test_client()


def sign_up_and_in(app, username):
    """Create a student account directly, sign in through the API, and return the client."""
    user = User(username=username, password_hash=hash_password(TEST_PASSWORD))
    db.session.add(user)
    db.session.commit()
    client = app.test_client()
    response = client.post(
        "/api/auth/login", json={"username": username, "password": TEST_PASSWORD}
    )
    assert response.status_code == 200
    client.user = user
    return client


def put_in_pool(module):
    """Put a saved module in its owner's Active Pool (teaching happens only there)."""
    db.session.add(PoolModule(user_id=module.user_id, study_module_id=module.id))
    db.session.commit()


def get_test_database_url():
    """Read TEST_DATABASE_URL from the environment, or from .env if present."""
    url = os.environ.get("TEST_DATABASE_URL")
    if url:
        return url
    return dotenv_values(PROJECT_ROOT / ".env").get("TEST_DATABASE_URL")


@pytest.fixture
def mysql_app():
    url = get_test_database_url()
    if not url:
        pytest.skip("TEST_DATABASE_URL is not set")

    if not make_url(url).database.endswith("_test"):
        pytest.fail("TEST_DATABASE_URL must point to a database ending in '_test'")

    class MySQLTestingConfig(TestingConfig):
        SQLALCHEMY_DATABASE_URI = url

    app = create_app(MySQLTestingConfig)
    app.before_request(forget_signed_in_student)

    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def sdk_options(monkeypatch):
    """Replace the real Gemini SDK client, so the options it is created with can be checked."""
    created = []

    def fake_sdk_client(**options):
        created.append(options)
        return SimpleNamespace(models=None)

    monkeypatch.setattr(gemini_client.genai, "Client", fake_sdk_client)
    return created
