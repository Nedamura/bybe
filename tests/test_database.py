from sqlalchemy import text

from bybe.extensions import db


def test_database_is_reachable(app):
    with app.app_context():
        result = db.session.execute(text("SELECT 1")).scalar()

    assert result == 1


def test_migrate_extension_is_registered(app):
    assert "migrate" in app.extensions