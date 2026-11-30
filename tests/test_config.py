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


def test_import_limits_are_configured(app):
    assert app.config["MAX_UPLOAD_BYTES"] == 5 * 1024 * 1024
    assert app.config["MAX_CONTENT_LENGTH"] > app.config["MAX_UPLOAD_BYTES"]
    assert app.config["MAX_PDF_PAGES"] == 100
    assert app.config["MODULE_MIN_WORDS"] == 100
    assert app.config["MODULE_MAX_WORDS"] == 10_000
    assert app.config["PDF_REPEATED_LINE_SHARE"] == 0.5
    assert app.config["DOMAIN_MIN_DISTINCT_TERMS"] == 3
    assert app.config["DOMAIN_MIN_TERM_SHARE"] == 0.02
    assert app.config["DOMAIN_SAMPLE_WORDS"] == 1500
    assert app.config["MAX_CONCEPTS_PER_MODULE"] == 30
    assert app.config["SEGMENT_CACHE_SIZE"] == 50
    assert app.config["OFFLINE_DRAFT_WORDS"] == 200


def test_gemini_retry_and_lesson_timeouts_are_configured(app):
    assert app.config["GEMINI_TIMEOUT_SECONDS"] == 60  # importing keeps its timeout
    assert app.config["GEMINI_RETRY_DELAY_SECONDS"] == 3
    assert app.config["GEMINI_LISTEN_TIMEOUT_SECONDS"] == 20
    assert app.config["GEMINI_QUESTION_TIMEOUT_SECONDS"] == 45
    assert app.config["GEMINI_GRADE_TIMEOUT_SECONDS"] == 45
    for setting in ("GEMINI_LISTEN_MODEL", "GEMINI_QUESTION_MODEL", "GEMINI_GRADE_MODEL"):
        assert setting in app.config


def test_lesson_free_check_limits_are_configured(app):
    assert app.config["LESSON_MIN_WORDS"] == 5  # DEC-035
    assert app.config["LESSON_MAX_WORDS"] == 600
    assert app.config["COPY_PHRASE_WORDS"] == 3
    assert app.config["COPY_MAX_SHARE"] == 0.40


def test_tests_never_use_a_real_gemini_key(app):
    assert app.config["GEMINI_API_KEY"] is None
    assert app.config["GEMINI_TIMEOUT_SECONDS"] == 60
