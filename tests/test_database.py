from sqlalchemy import text

from bybe.extensions import db


def test_database_is_reachable(app):
    with app.app_context():
        result = db.session.execute(text("SELECT 1")).scalar()

    assert result == 1