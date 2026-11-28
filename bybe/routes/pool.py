"""The Active Pool: the modules a student is studying now (DEC-029)."""

from flask import Blueprint, current_app, request
from flask_login import current_user, login_required

from bybe.extensions import db
from bybe.models import PoolModule, StudyModule, utc_now
from bybe.progress.pool import PoolFull, add_to_pool, pool_summary, remove_from_pool
from bybe.progress.rules import manila_day

bp = Blueprint("pool", __name__, url_prefix="/api/pool")


@bp.get("")
@login_required
def get_pool():
    return pool_summary(current_user.id, current_app.config)


@bp.post("")
@login_required
def add_module():
    """Add a module from the Library. Adding one that is already in the pool changes nothing."""
    module_id = (request.get_json(silent=True) or {}).get("module_id")
    module = db.session.get(StudyModule, module_id) if isinstance(module_id, int) else None
    if module is None or module.user_id != current_user.id:  # other students' modules stay hidden
        return {"error": "Study module not found."}, 404

    try:
        add_to_pool(current_user.id, module, current_app.config, manila_day(utc_now()))
    except PoolFull as error:
        return {"error_code": error.error_code, "error": error.message}, 409
    db.session.commit()
    return pool_summary(current_user.id, current_app.config), 201


@bp.delete("/<int:module_id>")
@login_required
def remove_module(module_id):
    """Take a module out of the pool. It stays in the Library, and Lino remembers its concepts."""
    entry = db.session.scalar(
        db.select(PoolModule).where(
            PoolModule.user_id == current_user.id, PoolModule.study_module_id == module_id
        )
    )
    if entry is None:
        return {"error": "That module is not in your Active Pool."}, 404

    remove_from_pool(current_user.id, entry, manila_day(utc_now()))
    db.session.commit()
    return pool_summary(current_user.id, current_app.config)
