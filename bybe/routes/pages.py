"""The pages students open in the browser (Phase 7, DEC-033).

Each page is a Flask template with one TypeScript file (compiled into bybe/static/js/) that calls
the JSON API. Pages that need an account send signed-out visitors to sign in.

GET /        Home
GET /login   Sign in (built in step 7.2)
"""

from pathlib import Path

from flask import Blueprint, current_app, render_template
from flask_login import login_required

bp = Blueprint("pages", __name__)


@bp.app_context_processor
def frontend_build():
    """Tell templates whether the TypeScript has been compiled, so a missing build is obvious
    while developing instead of a page that silently does nothing."""
    built = (Path(current_app.static_folder) / "js" / "api.js").is_file()
    return {"frontend_built": built}


@bp.get("/")
@login_required
def home():
    return render_template("home.html")


@bp.get("/login")
def login():
    return render_template("login.html")
