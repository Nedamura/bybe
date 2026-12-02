from flask import Blueprint, current_app, request
from flask_login import current_user, login_required
from sqlalchemy import case, func

from bybe.extensions import db
from bybe.importing.exceptions import StudyMaterialError, UngroundedConceptException
from bybe.importing.grounding import check_grounding
from bybe.importing.module_importer import StudyMaterial
from bybe.importing.pdf_extractor import PdfExtractor
from bybe.importing.reading import clean_reading, reading_blocks
from bybe.importing.subject_areas import GENERAL_COMPUTING, known_subject_area
from bybe.importing.text_validator import validate_word_count
from bybe.models import Concept, StudyModule
from bybe.progress.pool import PoolError, pool_module_ids, set_included

bp = Blueprint("modules", __name__, url_prefix="/api/modules")

TITLE_MAX_LENGTH = 200
SUBJECT_AREA_PROBLEM = "Choose a subject area from the list."


@bp.post("")
@login_required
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

    concepts, concepts_error = read_concepts(data.get("concepts"), content)
    if concepts_error:
        errors["concepts"] = concepts_error

    # The area the import preview suggested, or the student's choice (General Computing if none)
    subject_area = known_subject_area(data.get("subject_area", GENERAL_COMPUTING))
    if subject_area is None:
        errors["subject_area"] = SUBJECT_AREA_PROBLEM

    if errors:
        return {"errors": errors}, 400

    module = StudyModule(
        user_id=current_user.id,
        title=title.strip(),
        description=description,
        content=content,
        subject_area=subject_area,
    )
    for position, concept in enumerate(concepts, start=1):
        module.concepts.append(Concept(position=position, **concept))
    db.session.add(module)
    db.session.commit()  # one transaction: the module and all its concepts, or nothing

    data = module.to_dict(include_concepts=True)
    data["in_pool"] = False  # added to the Active Pool separately
    return data, 201


def read_concepts(raw_concepts, module_content):
    """Return (concepts, error message) for the optional concepts in a save request (DEC-021).

    Concepts are checked for shape, then by the grounding guard against the module content.
    """
    if raw_concepts is None:
        return [], None

    problem = concept_shape_problem(raw_concepts)
    if problem:
        return [], problem

    concepts = [
        {
            "title": raw["title"].strip(),
            "content": raw["content"],
            "key_terms": [term.strip() for term in raw.get("key_terms", [])],
            # The preview's reading version, kept only if it holds exactly the content's words
            # (DEC-041); otherwise the concept pop-up shows the plain text
            "reading": clean_reading(raw.get("reading"), raw["content"]),
        }
        for raw in raw_concepts
    ]
    if isinstance(module_content, str):
        try:
            check_grounding(module_content, concepts)
        except UngroundedConceptException as error:
            return [], error.message
    return concepts, None


def concept_shape_problem(raw_concepts):
    """Describe what is wrong with the shape of the concepts list, or return None."""
    limit = current_app.config["MAX_CONCEPTS_PER_MODULE"]
    if not isinstance(raw_concepts, list):
        return "Concepts must be a list."
    if len(raw_concepts) > limit:
        return f"A module can have at most {limit} concepts."

    for position, raw in enumerate(raw_concepts, start=1):
        if not isinstance(raw, dict):
            return f"Concept {position} must be an object."
        title = raw.get("title")
        if not isinstance(title, str) or not title.strip():
            return f"Concept {position} needs a title."
        if len(title.strip()) > TITLE_MAX_LENGTH:
            return f"Concept {position}'s title must be {TITLE_MAX_LENGTH} characters or fewer."
        if not isinstance(raw.get("content"), str):
            return f"Concept {position} needs content."
        key_terms = raw.get("key_terms", [])
        if not isinstance(key_terms, list) or not all(isinstance(term, str) for term in key_terms):
            return f"Concept {position}'s key terms must be a list of text."
    return None


def own_module(module_id):
    """The signed-in student's module, or None. Other students' modules stay hidden."""
    module = db.session.get(StudyModule, module_id)
    if module is None or module.user_id != current_user.id:
        return None
    return module


@bp.get("/<int:module_id>")
@login_required
def get_module(module_id):
    module = own_module(module_id)
    if module is None:
        return {"error": "Study module not found."}, 404

    data = module.to_dict(include_concepts=True)
    data["in_pool"] = module.id in pool_module_ids(current_user.id)
    # Each concept's notes arranged for reading in its pop-up (DEC-041): the stored reading
    # version, or one guessed from the text for concepts saved before reading versions were kept
    for concept, shown in zip(module.concepts, data["concepts"]):
        shown["reading"] = concept.reading or reading_blocks(concept.content, None, module.content)
    return data


@bp.patch("/<int:module_id>")
@login_required
def update_module(module_id):
    """Change a module's subject area: {"subject_area": one of the list}. Allowed at any time."""
    module = own_module(module_id)
    if module is None:
        return {"error": "Study module not found."}, 404

    subject_area = known_subject_area((request.get_json(silent=True) or {}).get("subject_area"))
    if subject_area is None:
        return {"errors": {"subject_area": SUBJECT_AREA_PROBLEM}}, 400

    module.subject_area = subject_area
    db.session.commit()
    data = module.to_dict()
    data["in_pool"] = module.id in pool_module_ids(current_user.id)
    return data


@bp.patch("/<int:module_id>/concepts/<int:concept_id>")
@login_required
def update_concept(module_id, concept_id):
    """Tick or untick a concept in the Library: {"included": true or false}.

    Only while the module is out of the Active Pool (409 MODULE_IN_POOL otherwise).
    """
    module = own_module(module_id)
    concept = db.session.get(Concept, concept_id) if module else None
    if concept is None or concept.study_module_id != module.id:
        return {"error": "Concept not found."}, 404

    included = (request.get_json(silent=True) or {}).get("included")
    if not isinstance(included, bool):
        return {"errors": {"included": "Included must be true or false."}}, 400

    try:
        set_included(current_user.id, concept, included)
    except PoolError as problem:
        return {"error_code": problem.error_code, "error": problem.message}, 409
    db.session.commit()
    return concept.to_dict()


@bp.get("")
@login_required
def list_modules():
    concept_count = func.count(Concept.id)
    # How many are ticked (studied), for the Library's "9 concepts · 7 ticked" (screen brief 3)
    included_count = func.coalesce(func.sum(case((Concept.included, 1), else_=0)), 0)
    rows = db.session.execute(
        db.select(StudyModule, concept_count, included_count)
        .where(StudyModule.user_id == current_user.id)
        .outerjoin(StudyModule.concepts)
        .group_by(StudyModule.id)
        .order_by(StudyModule.id)
    ).all()

    in_pool = pool_module_ids(current_user.id)
    modules = []
    for module, count, included in rows:
        data = module.to_dict()
        data["concept_count"] = count
        data["included_count"] = int(included)
        data["in_pool"] = module.id in in_pool
        modules.append(data)
    return {"modules": modules}


@bp.post("/extract")
@login_required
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


@bp.post("/analyze")
@login_required
def analyze_material():
    """Check and split an uploaded PDF or pasted text into a concept preview. Saves nothing."""
    try:
        material = read_material()
        validate_word_count(
            material.text,
            min_words=current_app.config["MODULE_MIN_WORDS"],
            max_words=current_app.config["MODULE_MAX_WORDS"],
        )
        preview = current_app.extensions["module_importer"].analyze(material)
    except StudyMaterialError as error:
        return {"error_code": error.error_code, "error": error.message}, 400

    return preview


def read_material():
    """Read the uploaded PDF or the pasted text as StudyMaterial."""
    if "file" in request.files:
        upload = request.files["file"]
        result = make_extractor().extract(upload.read())
        return StudyMaterial(
            "pdf", upload.filename, result.pages, result.bookmarks, result.line_styles
        )

    text = pasted_text(request.get_json(silent=True) or {})
    return StudyMaterial("text", None, [text])


@bp.errorhandler(413)
def request_too_large(error):
    """Turn Flask's 'request too large' page into a JSON error."""
    limit_mb = current_app.config["MAX_UPLOAD_BYTES"] // (1024 * 1024)
    return {
        "error_code": "FILE_TOO_LARGE",
        "error": f"This upload is too large. The limit is {limit_mb} MB.",
    }, 413


def make_extractor():
    """A PdfExtractor using the app's limits."""
    return PdfExtractor(
        max_bytes=current_app.config["MAX_UPLOAD_BYTES"],
        max_pages=current_app.config["MAX_PDF_PAGES"],
        repeated_line_share=current_app.config["PDF_REPEATED_LINE_SHARE"],
    )


def preview_from_pdf(upload):
    """Extract a PDF upload into a preview dictionary."""
    result = make_extractor().extract(upload.read())

    return {
        "source": "pdf",
        "filename": upload.filename,
        "page_count": result.page_count,
        "text": result.text,
        "pages": [
            {"number": number, "text": text} for number, text in enumerate(result.pages, start=1)
        ],
    }


def pasted_text(data):
    """The pasted text from a JSON body, or StudyMaterialError if there is none."""
    text = data.get("text")
    if not isinstance(text, str) or not text.strip():
        raise StudyMaterialError("NO_MATERIAL", "Upload a PDF file or send some text.")
    return text.strip()


def preview_from_text(data):
    """Turn pasted text into a preview dictionary."""
    text = pasted_text(data)

    return {
        "source": "text",
        "filename": None,
        "page_count": None,
        "text": text,
        "pages": [],
    }
