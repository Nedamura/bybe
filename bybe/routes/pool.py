"""The Active Pool: the modules a student is studying now (DEC-029).

GET    /api/pool                          the pool, with what each module needs
POST   /api/pool                          add or return a module {"module_id"}
DELETE /api/pool/<module_id>              remove (pause) a module
GET    /api/pool/<module_id>/concepts     a pool module's ticked concepts, by what they need
"""

from flask import Blueprint, current_app, request
from flask_login import current_user, login_required

from bybe.extensions import db
from bybe.models import PoolModule, StudyModule, utc_now
from bybe.progress.pool import (
    PoolError,
    add_to_pool,
    concepts_by_status,
    pool_summary,
    remove_from_pool,
)
from bybe.progress.planner import next_up_module_id, plan_module
from bybe.progress.rules import manila_day

bp = Blueprint("pool", __name__, url_prefix="/api/pool")


def today():
    return manila_day(utc_now())


def summary():
    """The pool summary, with the "Next up" module's id for the Teach page (DEC-037), and for each
    module the lesson its next session would teach, for the cards that lead with it (DEC-044):
    a planned lesson (concept_id, concept_title, reason, ...) or None when nothing is due."""
    reply = pool_summary(current_user.id, current_app.config, today())
    reply["next_up_module_id"] = next_up_module_id(current_user.id, today())
    for module in reply["modules"]:
        study_module = db.session.get(StudyModule, module["id"])
        lessons = plan_module(study_module, current_user.id, current_app.config, today())["lessons"]
        module["next_lesson"] = lessons[0] if lessons else None
    return reply


def own_pool_entry(module_id):
    """The signed-in student's pool entry for this module, or None."""
    return db.session.scalar(
        db.select(PoolModule).where(
            PoolModule.user_id == current_user.id, PoolModule.study_module_id == module_id
        )
    )


def not_in_pool():
    return {"error": "That module is not in Studying Now."}, 404


@bp.get("")
@login_required
def get_pool():
    return summary()


@bp.post("")
@login_required
def add_module():
    """Add a module from the Library. Adding one that is already in the pool changes nothing."""
    module_id = (request.get_json(silent=True) or {}).get("module_id")
    whole_number = isinstance(module_id, int) and not isinstance(module_id, bool)
    module = db.session.get(StudyModule, module_id) if whole_number else None
    if module is None or module.user_id != current_user.id:  # other students' modules stay hidden
        return {"error": "Study module not found."}, 404

    try:
        add_to_pool(current_user.id, module, current_app.config, today())
    except PoolError as error:
        return {"error_code": error.error_code, "error": error.message}, 409
    db.session.commit()
    return summary(), 201


@bp.delete("/<int:module_id>")
@login_required
def remove_module(module_id):
    """Take a module out of the pool. It stays in the Library, and Lino remembers its concepts."""
    entry = own_pool_entry(module_id)
    if entry is None:
        return not_in_pool()

    remove_from_pool(current_user.id, entry, today())
    db.session.commit()
    return summary()


@bp.get("/<int:module_id>/concepts")
@login_required
def module_concepts(module_id):
    """For Choose what to teach: the module's ticked concepts, most important first."""
    entry = own_pool_entry(module_id)
    if entry is None:
        return not_in_pool()

    return {
        "module_id": module_id,
        "title": entry.study_module.title,
        "concepts": concepts_by_status(
            current_user.id, entry.study_module, today(), current_app.config
        ),
    }
