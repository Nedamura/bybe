from flask import Blueprint, current_app, request
from sqlalchemy import func

from bybe.extensions import db
from bybe.importing.exceptions import StudyMaterialError
from bybe.importing.pdf_extractor import PdfExtractor
from bybe.importing.text_validator import validate_word_count
from bybe.models import Concept, StudyModule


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

    return module.to_dict(include_concepts=True), 201


@bp.get("/<int:module_id>")
def get_module(module_id):
    module = db.session.get(StudyModule, module_id)
    if module is None:
        return {"error": "Study module not found."}, 404

    return module.to_dict(include_concepts=True)


@bp.get("")
def list_modules():
    concept_count = func.count(Concept.id)
    rows = db.session.execute(
        db.select(StudyModule, concept_count)
        .outerjoin(StudyModule.concepts)
        .group_by(StudyModule.id)
        .order_by(StudyModule.id)
    ).all()

    modules = []
    for module, count in rows:
        data = module.to_dict()
        data["concept_count"] = count
        modules.append(data)
    return {"modules": modules}


@bp.post("/extract")
def extract_material():
    """Preview the text of an uploaded PDF or pasted text. Saves nothing."""
    try:
        if "file" in request.files:
            preview = preview_from_pdf(request.files["file"])
        else:
            preview = preview_from_text(request.get_json(silent=True) or {})

        preview["word_count"] = validate_word_count(
            preview["text"],
            min_words=current_app.config["MODULE_MIN_WORDS"],
            max_words=current_app.config["MODULE_MAX_WORDS"],
        )
    except StudyMaterialError as error:
        return {"error_code": error.error_code, "error": error.message}, 400

    return preview


@bp.errorhandler(413)
def request_too_large(error):
    """Turn Flask's 'request too large' page into a JSON error."""
    limit_mb = current_app.config["MAX_UPLOAD_BYTES"] // (1024 * 1024)
    return {
        "error_code": "FILE_TOO_LARGE",
        "error": f"This upload is too large. The limit is {limit_mb} MB.",
    }, 413


def preview_from_pdf(upload):
    """Extract a PDF upload into a preview dictionary."""
    extractor = PdfExtractor(
        max_bytes=current_app.config["MAX_UPLOAD_BYTES"],
        max_pages=current_app.config["MAX_PDF_PAGES"],
        repeated_line_share=current_app.config["PDF_REPEATED_LINE_SHARE"],
    )
    result = extractor.extract(upload.read())

    return {
        "source": "pdf",
        "filename": upload.filename,
        "page_count": result.page_count,
        "text": result.text,
        "pages": [
            {"number": number, "text": text}
            for number, text in enumerate(result.pages, start=1)
        ],
    }


def preview_from_text(data):
    """Turn pasted text into a preview dictionary."""
    text = data.get("text")
    if not isinstance(text, str) or not text.strip():
        raise StudyMaterialError("NO_MATERIAL", "Upload a PDF file or send some text.")

    return {
        "source": "text",
        "filename": None,
        "page_count": None,
        "text": text.strip(),
        "pages": [],
    }
