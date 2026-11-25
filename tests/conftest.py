import os
from pathlib import Path
from types import SimpleNamespace

import pytest
from dotenv import dotenv_values
from sqlalchemy.engine import make_url

from bybe import create_app
from bybe.ai import gemini_client
from bybe.config import TestingConfig
from bybe.extensions import db

PROJECT_ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture
def app():
    app = create_app(TestingConfig)

    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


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
