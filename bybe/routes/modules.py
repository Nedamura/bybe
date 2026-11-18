from flask import Blueprint, request

from bybe.extensions import db
from bybe.models import StudyModule

bp = Blueprint("modules", __name__, url_prefix="/api/modules")

TITLE_MAX_LENGTH = 200


@bp.post("")
def create_module():
    data = request.get_json(silent=True) or {}

    title = data.get("title")
    content = data.get("content")
    description = data.get("description")

    errors = {}
    if not isinstance(title, str) or not title.strip():
        errors["title"] = "Title is required."
    elif len(title.strip()) > TITLE_MAX_LENGTH:
        errors["title"] = f"Title must be {TITLE_MAX_LENGTH} characters or fewer."

    if not isinstance(content, str) or not content.strip():
        errors["content"] = "Content is required."

    if errors:
        return {"errors": errors}, 400

    module = StudyModule(
        title=title.strip(),
        description=description,
        content=content,
    )
    db.session.add(module)
    db.session.commit()

    return module.to_dict(), 201


@bp.get("/<int:module_id>")
def get_module(module_id):
    module = db.session.get(StudyModule, module_id)
    if module is None:
        return {"error": "Study module not found."}, 404

    return module.to_dict()


@bp.get("")
def list_modules():
    modules = db.session.scalars(
        db.select(StudyModule).order_by(StudyModule.id)
    ).all()

    return {"modules": [module.to_dict() for module in modules]}