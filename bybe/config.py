import os

class Config:
    """Settings shared by every environment."""

    SECRET_KEY = os.environ.get("SECRET_KEY")


class DevelopmentConfig(Config):
    """Settings for running Bybe on your own computer."""


class TestingConfig(Config):
    """Settings for automated tests."""

    TESTING = True
    SECRET_KEY = "test-secret-key"