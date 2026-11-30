"""The pages students open in the browser (Phase 7, DEC-033).

Each page is a Flask template with one TypeScript file (compiled into bybe/static/js/) that calls
the JSON API. Pages that need an account send signed-out visitors to sign in.

GET /         Home
GET /teach    Teach (step 7.5)
GET /library  Library (step 7.4)
GET /profile  Profile (step 7.9)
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
    return render_template("home.html", active_page="home")


# Pages of the app frame that later steps build (DEC-033). Until then they show a short note, so
# the sidebar's links work.
COMING_LATER = {
    "teach": ("Teach", "7.5"),
    "library": ("Library", "7.4"),
    "profile": ("Profile", "7.9"),
}


@bp.get("/teach")
@login_required
def teach():
    return coming_later("teach")


@bp.get("/library")
@login_required
def library():
    return coming_later("library")


@bp.get("/profile")
@login_required
def profile():
    return coming_later("profile")


def coming_later(page):
    title, step = COMING_LATER[page]
    return render_template("coming_later.html", active_page=page, title=title, step=step)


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
