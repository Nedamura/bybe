import pytest

from bybe import create_app
from bybe.config import Config


def test_app_uses_testing_config(app):
    assert app.config["TESTING"] is True


def test_missing_secret_key_raises_error():
    class NoSecretConfig(Config):
        SECRET_KEY = None

    with pytest.raises(RuntimeError):
        create_app(NoSecretConfig)