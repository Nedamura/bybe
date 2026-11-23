import pytest
from sqlalchemy.exc import IntegrityError

from bybe.extensions import db
from bybe.models import Concept, StudyModule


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


def make_module_with_concepts(*positions):
    """Save a module with one concept at each given position, in the order given."""
    module = StudyModule(title="Recursion", content="Base case. Recursive case.")
    for position in positions:
        module.concepts.append(
            Concept(position=position, title=f"Concept {position}", content="Base case.")
        )
    db.session.add(module)
    db.session.commit()
    return module.id


def test_concept_can_be_saved_and_loaded(app):
    module = StudyModule(title="SQL", content="A primary key identifies each row.")
    module.concepts.append(Concept(
        position=1,
        title="Primary keys",
        content="A primary key identifies each row.",
        key_terms=["primary key", "row"],
    ))
    db.session.add(module)
    db.session.commit()
    module_id = module.id

    db.session.expunge_all()
    concept = db.session.get(StudyModule, module_id).concepts[0]

    assert concept.title == "Primary keys"
    assert concept.content == "A primary key identifies each row."
    assert concept.key_terms == ["primary key", "row"]
    assert concept.study_module.id == module_id


def test_key_terms_default_to_an_empty_list(app):
    module_id = make_module_with_concepts(1)

    db.session.expunge_all()

    assert db.session.get(StudyModule, module_id).concepts[0].key_terms == []


def test_concepts_load_in_position_order(app):
    module_id = make_module_with_concepts(3, 1, 2)

    db.session.expunge_all()
    positions = [concept.position for concept in db.session.get(StudyModule, module_id).concepts]

    assert positions == [1, 2, 3]


def test_deleting_a_module_deletes_its_concepts(app):
    module_id = make_module_with_concepts(1, 2)

    db.session.delete(db.session.get(StudyModule, module_id))
    db.session.commit()

    assert db.session.scalars(db.select(Concept)).all() == []


def test_two_concepts_cannot_share_a_position(app):
    with pytest.raises(IntegrityError):
        make_module_with_concepts(1, 1)


@pytest.mark.mysql
def test_concepts_work_in_mysql(mysql_app):
    module_id = make_module_with_concepts(2, 1)
    long_content = "word " * 20_000
    concept = db.session.get(StudyModule, module_id).concepts[0]
    concept.content = long_content
    concept.key_terms = ["primary key", "café"]
    db.session.commit()

    db.session.expunge_all()
    loaded = db.session.get(StudyModule, module_id).concepts

    assert [c.position for c in loaded] == [1, 2]
    assert loaded[0].content == long_content
    assert loaded[0].key_terms == ["primary key", "café"]