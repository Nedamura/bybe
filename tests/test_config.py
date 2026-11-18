import pytest

from bybe import create_app
from bybe.config import Config, TestingConfig


def test_app_uses_testing_config(app):
    assert app.config["TESTING"] is True


def test_missing_secret_key_raises_error():
    class NoSecretConfig(Config):
        SECRET_KEY = None

    with pytest.raises(RuntimeError, match="SECRET_KEY"):
        create_app(NoSecretConfig)

def test_missing_database_url_raises_error():
    class NoDatabaseConfig(TestingConfig):
        SQLALCHEMY_DATABASE_URI = None

    with pytest.raises(RuntimeError, match="DATABASE_URL"):
        create_app(NoDatabaseConfig)