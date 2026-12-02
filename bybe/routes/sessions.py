"""Teaching session endpoints (DEC-028).

POST /api/sessions/plan            preview today's plan (saves nothing)
POST /api/sessions                 start a session, saving its plan with it (Lino picks, or the
                                   student's chosen concepts of one pool module)
GET  /api/sessions/<id>            the session, its lessons, and its results
POST /api/sessions/<id>/lessons    teach Lino a concept: the first explanation, or a reply in the
                                   same Teach Lino conversation (DEC-033 item 4); with
                                   {"lesson_type": "jargon"}, a Jargon Buster explanation, or
                                   {"lesson_type": "analogy", "analogy"}, Analogy Craft: detours
                                   Lino leads the student into (DEC-042, DEC-043)
POST /api/sessions/<id>/detours/skip  {"concept_id"}: "Skip this", back to the chat (DEC-043)
POST /api/sessions/<id>/tries      {"concept_id"}: Lino Tries It, his attempt (DEC-042)
POST /api/sessions/<id>/tries/<try_id>/pick  {"choice"}: the part the student thinks is wrong
POST /api/sessions/<id>/dev/detour  {"concept_id", "kind", "term", "format"}: dev options only
                                   (debug mode): start a detour now, whatever Lino's state
POST /api/sessions/<id>/knowledge-check        the session's one question to Lino before
                                               seatwork, and his answer (DEC-031 item 3)
POST /api/sessions/<id>/knowledge-check/reply  the student's one reply to his answer
POST /api/sessions/<id>/finish     Lino's seatwork and grading
"""

from flask import Blueprint, current_app, request
from flask_login import current_user, login_required

from bybe.ai.exceptions import AIServiceUnavailable
from bybe.extensions import db
from bybe.lessons.exceptions import LessonError
from bybe.lessons.detours import detour_for
from bybe.lessons.knowledge_check import CheckNotAllowed
from bybe.lessons.tries import try_to_dict
from bybe.lessons.opening import add_opening_questions
from bybe.lessons.teaching import (
    LESSON_TYPES,
    ConversationFull,
    NoFollowUp,
    NotInPool,
    SessionFinished,
    SessionFull,
    ask_knowledge_check,
    bust_jargon,
    craft_analogy,
    finish_session,
    force_detour,
    pick_mistake,
    messages_left,
    reply_to_knowledge_check,
    skip_detour,
    start_lino_try,
    teach_lesson,
)
from bybe.models import Concept, LinoTry, StudyModule, TeachingSession, utc_now
from bybe.progress.planner import plan_chosen, plan_session
from bybe.progress.pool import PoolError
from bybe.progress.rules import manila_day

bp = Blueprint("sessions", __name__, url_prefix="/api/sessions")

def lino_unavailable():
    """Gemini can't be reached: the duck is "taking a nap" (called by the student's name for it)."""
    return (
        {
            "error_code": "LINO_UNAVAILABLE",
            "error": f"{current_user.lino_name} is taking a nap. "
            "Please try again in a few minutes.",
        },
        503,
    )


def error(error_code, message, status):
    return {"error_code": error_code, "error": message}, status


def session_not_found():
    return error("SESSION_NOT_FOUND", "Teaching session not found.", 404)


def own_session(session_id):
    """The signed-in student's session with this id, or None (others' sessions stay hidden)."""
    teaching_session = db.session.get(TeachingSession, session_id)
    if teaching_session is None or teaching_session.user_id != current_user.id:
        return None
    return teaching_session


def own_concept(concept_id):
    """The concept with this id if it belongs to one of the signed-in student's modules, or None."""
    concept = db.session.get(Concept, concept_id)
    if concept is None or concept.study_module.user_id != current_user.id:
        return None
    return concept


def own_module(data):
    """The module named by data["module_id"] if it belongs to the signed-in student, or None."""
    module_id = data.get("module_id")
    whole_number = isinstance(module_id, int) and not isinstance(module_id, bool)
    module = db.session.get(StudyModule, module_id) if whole_number else None
    if module is None or module.user_id != current_user.id:
        return None
    return module


def plan_for(data):
    """The plan for a request body (DEC-037), or an error reply:
    - {"module_id", "concept_ids"}: Choose what to teach (that module's chosen concepts);
    - {"module_id"}: Lino plans within that Studying Now module (a module card's Start);
    - nothing: Lino plans for the "Next up" module.
    """
    today = manila_day(utc_now())
    module = None
    if "module_id" in data or "concept_ids" in data:
        module = own_module(data)
        if module is None:
            return error("MODULE_NOT_FOUND", "Study module not found.", 404)
    try:
        if "concept_ids" in data:
            return plan_chosen(
                current_user.id, module, data.get("concept_ids"), current_app.config, today
            )
        return plan_session(
            current_user.id, current_app.config, today, module.id if module else None
        )
    except PoolError as problem:
        return error(problem.error_code, problem.message, 400)


@bp.post("/plan")
@login_required
def preview_plan():
    """What the session builder would plan right now (optionally for {"module_id"}). Saves
    nothing."""
    return plan_for(request.get_json(silent=True) or {})


@bp.post("")
@login_required
def start_session():
    """Start a session with a fresh plan, built here (a plan sent by the browser isn't trusted),
    with Lino's opening questions written for it (DEC-040).

    No body: Lino plans for the "Next up" module. {"module_id"}: Lino plans within that module.
    {"module_id", "concept_ids"}: Choose what to teach (one pool module).
    """
    plan = plan_for(request.get_json(silent=True) or {})
    if isinstance(plan, tuple):  # an error reply
        return plan

    # Lino's opening question for each lesson (DEC-040): one Gemini request, or the fixed lines
    services = current_app.extensions["lesson_services"]
    add_opening_questions(plan, current_user.id, services.opener)

    teaching_session = TeachingSession(user_id=current_user.id, plan=plan)
    db.session.add(teaching_session)
    db.session.commit()
    return session_data(teaching_session), 201


@bp.get("/<int:session_id>")
@login_required
def get_session(session_id):
    teaching_session = own_session(session_id)
    if teaching_session is None:
        return session_not_found()
    return session_data(teaching_session)


def session_data(teaching_session):
    """The session as JSON; an open session also has its detours."""
    data = teaching_session.to_dict()
    if not teaching_session.is_finished:
        data["detours"] = detours(teaching_session)
        data["tries"] = [try_to_dict(lino_try) for lino_try in teaching_session.tries]
    return data


def detours(teaching_session):
    """{concept id (as text): the detour Lino is leading the student into, or None} for each
    concept taught in the open session (DEC-043), so a reopened session goes on where it was."""
    concepts = {attempt.concept_id: attempt.concept for attempt in teaching_session.attempts}
    return {
        str(concept_id): detour_for(teaching_session, concept, current_app.config)
        for concept_id, concept in concepts.items()
    }


@bp.post("/<int:session_id>/lessons")
@login_required
def add_lesson(session_id):
    teaching_session = own_session(session_id)
    if teaching_session is None:
        return session_not_found()

    data = request.get_json(silent=True) or {}
    concept_id = data.get("concept_id")
    lesson_type = data.get("lesson_type", "feynman")
    explanation = data.get("explanation")

    if not isinstance(concept_id, int) or isinstance(concept_id, bool):
        return error("NO_CONCEPT", f"Choose a concept to teach {current_user.lino_name}.", 400)
    if lesson_type not in LESSON_TYPES:
        return error("UNKNOWN_LESSON_TYPE", "That lesson type isn't available yet.", 400)
    if not isinstance(explanation, str) or not explanation.strip():
        name = current_user.lino_name
        return error("NO_EXPLANATION", f"Please write an explanation for {name}.", 400)

    concept = own_concept(concept_id)
    if concept is None:
        return error("CONCEPT_NOT_FOUND", "Concept not found.", 404)

    services = current_app.extensions["lesson_services"]
    config = current_app.config
    try:
        if lesson_type == "analogy":
            attempt = craft_analogy(
                teaching_session, concept, data.get("analogy"), explanation, services, config
            )
        else:
            teach = bust_jargon if lesson_type == "jargon" else teach_lesson
            attempt = teach(teaching_session, concept, explanation, services, config)
    except (SessionFinished, SessionFull, ConversationFull, NotInPool, NoFollowUp) as problem:
        return error(problem.error_code, problem.message, 409)
    except LessonError as problem:
        return error(problem.error_code, problem.message, 400)
    except AIServiceUnavailable:
        return lino_unavailable()

    data = attempt.to_dict()
    # How many more replies the student can send about this concept (DEC-033 item 4)
    data["messages_left"] = messages_left(teaching_session, concept, config)
    # Lino's next step (DEC-043): the detour he leads the student into now, or None for the chat
    data["detour"] = detour_for(teaching_session, concept, config)
    return data, 201


@bp.post("/<int:session_id>/detours/skip")
@login_required
def skip(session_id):
    """{"concept_id"}: "Skip this", back to the chat without answering the detour (DEC-043)."""
    teaching_session = own_session(session_id)
    if teaching_session is None:
        return session_not_found()
    concept_id = (request.get_json(silent=True) or {}).get("concept_id")
    concept = own_concept(concept_id) if isinstance(concept_id, int) else None
    if concept is None:
        return error("CONCEPT_NOT_FOUND", "Concept not found.", 404)
    try:
        skip_detour(teaching_session, concept, current_app.config)
    except (SessionFinished, NoFollowUp) as problem:
        return error(problem.error_code, problem.message, 409)
    return {"detour": detour_for(teaching_session, concept, current_app.config)}


@bp.post("/<int:session_id>/tries")
@login_required
def start_try_route(session_id):
    """{"concept_id"}: Lino Tries It (DEC-042, DEC-043). Replies with his attempt (without the
    answer) and his next step."""
    teaching_session = own_session(session_id)
    if teaching_session is None:
        return session_not_found()
    concept_id = (request.get_json(silent=True) or {}).get("concept_id")
    concept = own_concept(concept_id) if isinstance(concept_id, int) else None
    if concept is None:
        return error("CONCEPT_NOT_FOUND", "Concept not found.", 404)
    services = current_app.extensions["lesson_services"]
    try:
        lino_try = start_lino_try(teaching_session, concept, services, current_app.config)
    except (SessionFinished, SessionFull, NotInPool, NoFollowUp) as problem:
        return error(problem.error_code, problem.message, 409)
    except AIServiceUnavailable:
        return lino_unavailable()
    detour = detour_for(teaching_session, concept, current_app.config)
    return {"try": try_to_dict(lino_try), "detour": detour}, 201


@bp.post("/<int:session_id>/tries/<int:try_id>/pick")
@login_required
def pick_route(session_id, try_id):
    """{"choice"}: the part the student thinks is Lino's mistake. Replies with whether it was
    right, the try (the hint after a wrong pick; the answer once solved), and his next step."""
    teaching_session = own_session(session_id)
    lino_try = db.session.get(LinoTry, try_id)
    if teaching_session is None or lino_try is None or lino_try.teaching_session_id != session_id:
        return session_not_found()
    choice = (request.get_json(silent=True) or {}).get("choice")
    try:
        right = pick_mistake(teaching_session, lino_try, choice)
    except (SessionFinished, NoFollowUp) as problem:
        return error(problem.error_code, problem.message, 409)
    except LessonError as problem:
        return error(problem.error_code, problem.message, 400)
    detour = detour_for(teaching_session, lino_try.concept, current_app.config)
    return {"right": right, "try": try_to_dict(lino_try), "detour": detour}


@bp.post("/<int:session_id>/dev/detour")
@login_required
def dev_detour(session_id):
    """Dev options (/devoptions): start a detour now on a concept, whatever Lino's state and the
    limits. Only while the server runs in debug mode (a local `flask run`); otherwise it doesn't
    exist (404), so a deployed Bybe never offers it."""
    if not current_app.debug:
        return error("NOT_FOUND", "Not found.", 404)
    teaching_session = own_session(session_id)
    if teaching_session is None:
        return session_not_found()
    data = request.get_json(silent=True) or {}
    concept_id = data.get("concept_id")
    concept = own_concept(concept_id) if isinstance(concept_id, int) else None
    if concept is None:
        return error("CONCEPT_NOT_FOUND", "Concept not found.", 404)
    try:
        detour = force_detour(
            teaching_session,
            concept,
            data.get("kind"),
            data.get("term"),
            data.get("format"),
            current_app.config,
        )
    except SessionFinished as problem:
        return error(problem.error_code, problem.message, 409)
    except LessonError as problem:
        return error(problem.error_code, problem.message, 400)
    return {"detour": detour}


@bp.post("/<int:session_id>/knowledge-check")
@login_required
def knowledge_check(session_id):
    """{"concept_id", "question"}: the session's one Knowledge Check question (DEC-031 item 3).
    Replies with the saved knowledge_check: Lino's answer, built only from what was taught."""
    teaching_session = own_session(session_id)
    if teaching_session is None:
        return session_not_found()
    data = request.get_json(silent=True) or {}
    concept_id, question = data.get("concept_id"), data.get("question")
    if not isinstance(concept_id, int) or isinstance(concept_id, bool):
        return error("NO_CONCEPT", "Choose a concept from this session.", 400)
    if not isinstance(question, str) or not question.strip():
        return error("NO_QUESTION", f"Please write your question for {current_user.lino_name}.", 400)
    concept = own_concept(concept_id)
    if concept is None:
        return error("CONCEPT_NOT_FOUND", "Concept not found.", 404)

    services = current_app.extensions["lesson_services"]
    try:
        check = ask_knowledge_check(
            teaching_session, concept, question, services, current_app.config
        )
    except (SessionFinished, CheckNotAllowed) as problem:
        return error(problem.error_code, problem.message, 409)
    except LessonError as problem:
        return error(problem.error_code, problem.message, 400)
    except AIServiceUnavailable:
        return lino_unavailable()
    return check, 201


@bp.post("/<int:session_id>/knowledge-check/reply")
@login_required
def knowledge_check_reply(session_id):
    """{"explanation"}: the student's one reply to Lino's Knowledge Check answer, a Teach Lino
    message about that concept (it counts for seatwork). Replies with the saved lesson."""
    teaching_session = own_session(session_id)
    if teaching_session is None:
        return session_not_found()
    explanation = (request.get_json(silent=True) or {}).get("explanation")
    if not isinstance(explanation, str) or not explanation.strip():
        return error("NO_EXPLANATION", f"Please write your reply to {current_user.lino_name}.", 400)

    services = current_app.extensions["lesson_services"]
    try:
        attempt = reply_to_knowledge_check(
            teaching_session, explanation, services, current_app.config
        )
    except (SessionFinished, CheckNotAllowed, NotInPool) as problem:
        return error(problem.error_code, problem.message, 409)
    except LessonError as problem:
        return error(problem.error_code, problem.message, 400)
    except AIServiceUnavailable:
        return lino_unavailable()
    return attempt.to_dict(), 201


@bp.post("/<int:session_id>/finish")
@login_required
def finish(session_id):
    teaching_session = own_session(session_id)
    if teaching_session is None:
        return session_not_found()

    services = current_app.extensions["lesson_services"]
    try:
        finish_session(teaching_session, services, current_app.config)
    except LessonError as problem:
        return error(problem.error_code, problem.message, 400)
    except AIServiceUnavailable:
        return lino_unavailable()

    return teaching_session.to_dict()
