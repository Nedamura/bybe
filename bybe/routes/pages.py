"""The pages students open in the browser (Phase 7, DEC-033).

Each page is a Flask template with one TypeScript file (compiled into bybe/static/js/) that calls
the JSON API. Pages that need an account send signed-out visitors to sign in.

GET /         Home
GET /login    Log in
GET /signup   Create an account
"""

from pathlib import Path

from flask import Blueprint, current_app, redirect, render_template, request
from flask_login import current_user, login_required

bp = Blueprint("pages", __name__)


@bp.app_context_processor
def frontend_build():
    """Tell templates whether the TypeScript has been compiled, so a missing build is obvious
    while developing instead of a page that silently does nothing."""
    built = (Path(current_app.static_folder) / "js" / "api.js").is_file()
    return {"frontend_built": built}


def safe_next(value):
    """The page to go to after signing in: only a path on Bybe itself, otherwise Home.

    Refusing anything else stops a link like /login?next=https://evil.example from sending a
    student to another site after they sign in (an "open redirect").
    """
    if (
        not isinstance(value, str)
        or not value.startswith("/")
        or value.startswith("//")
        or "\\" in value
        or any(ord(character) < 32 for character in value)
    ):
        return "/"
    return value


@bp.get("/")
@login_required
def home():
    return render_template("home.html")


@bp.get("/login")
def login():
    if current_user.is_authenticated:
        return redirect(safe_next(request.args.get("next")))
    return render_template("login.html")


@bp.get("/signup")
def signup():
    if current_user.is_authenticated:
        return redirect("/")
    return render_template("signup.html")
