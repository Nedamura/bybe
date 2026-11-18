import pytest
from sqlalchemy.exc import IntegrityError

from bybe.extensions import db
from bybe.models import StudyModule


def test_study_module_can_be_saved_and_loaded(app):
    module = StudyModule(title="Recursion", content="A function that calls itself.")
    db.session.add(module)
    db.session.commit()
    module_id = module.id

    db.session.expunge_all()
    loaded = db.session.get(StudyModule, module_id)

    assert loaded.title == "Recursion"
    assert loaded.content == "A function that calls itself."
    assert loaded.description is None
    assert loaded.created_at is not None
    assert loaded.updated_at is not None


def test_study_module_requires_title(app):
    db.session.add(StudyModule(content="Some content"))

    with pytest.raises(IntegrityError):
        db.session.commit()


@pytest.mark.mysql
def test_long_content_fits_in_mysql(mysql_app):
    long_content = "word " * 20_000  # 100,000 characters: too big for MySQL TEXT

    module = StudyModule(title="Long module", content=long_content)
    db.session.add(module)
    db.session.commit()
    module_id = module.id

    db.session.expunge_all()
    loaded = db.session.get(StudyModule, module_id)

    assert loaded.content == long_content