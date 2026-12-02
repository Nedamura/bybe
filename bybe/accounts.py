"""Student accounts: rules for usernames, passwords, and Lino's look, and sign-in setup (DEC-029).

Passwords are only ever stored as Werkzeug hashes and are never logged or returned.
"""

import re

from flask import current_app, redirect, request, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from bybe.extensions import db, login_manager
from bybe.models import User

USERNAME_PATTERN = re.compile(r"^[A-Za-z0-9_]{3,30}$")
PASSWORD_MIN_LENGTH = 8
PASSWORD_MAX_LENGTH = 128  # long enough for passphrases; stops huge inputs from slowing hashing
LINO_NAME_MAX_LENGTH = 10  # short enough to fit on one line on the Profile (owner, 2026-12-02)
LINO_COLORS = ("yellow", "white", "brown", "grey", "blue", "pink")

# Write requests may only carry JSON (plain HTML forms from other sites can't send it), except the
# endpoints that accept file uploads
WRITE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}
UPLOAD_PATHS = {"/api/modules/extract", "/api/modules/analyze"}


def username_problem(username):
    """Describe what is wrong with a username, or return None."""
    if not isinstance(username, str) or not USERNAME_PATTERN.match(username):
        return "Use 3 to 30 letters, numbers, or underscores."
    return None


def password_problem(password):
    """Describe what is wrong with a password, or return None."""
    if not isinstance(password, str) or len(password) < PASSWORD_MIN_LENGTH:
        return f"Use at least {PASSWORD_MIN_LENGTH} characters."
    if len(password) > PASSWORD_MAX_LENGTH:
        return f"Use at most {PASSWORD_MAX_LENGTH} characters."
    return None


def lino_name_problem(name):
    if not isinstance(name, str) or not name.strip():
        return "Give your duck a name."
    if len(name.strip()) > LINO_NAME_MAX_LENGTH:
        return f"Use at most {LINO_NAME_MAX_LENGTH} characters."
    return None


def lino_color_problem(color):
    if color not in LINO_COLORS:
        return f"Choose one of: {', '.join(LINO_COLORS)}."
    return None


def hash_password(password):
    return generate_password_hash(password, method=current_app.config["PASSWORD_HASH_METHOD"])


def find_user(username):
    """The account with this username (any capitalisation), or None."""
    if not isinstance(username, str):
        return None
    return db.session.scalar(db.select(User).where(User.username == username.strip().lower()))


def check_login(username, password):
    """The account if the username and password match, otherwise None.

    A password is checked even when the username does not exist, so the reply takes about the
    same time either way and does not reveal which usernames are taken.
    """
    user = find_user(username)
    if not isinstance(password, str):
        return None
    if user is None:
        check_password_hash(hash_password("not-a-real-password"), password)
        return None
    return user if check_password_hash(user.password_hash, password) else None


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


@login_manager.unauthorized_handler
def not_signed_in():
    """The API answers with JSON; a page sends the student to sign in (DEC-033 item 1)."""
    if request.path.startswith("/api/"):
        return {"error_code": "NOT_SIGNED_IN", "error": "Please sign in first."}, 401
    # Only the path is passed on, so signing in can bring the student back to this page
    return redirect(url_for("pages.login", next=request.path))


def require_json_writes():
    """Refuse write requests whose body is not JSON (except file uploads). Runs before requests."""
    if request.method not in WRITE_METHODS or not request.path.startswith("/api/"):
        return None
    if not request.content_length:
        return None  # no body at all, such as "start a session"
    if request.is_json:
        return None
    if request.mimetype == "multipart/form-data" and request.path in UPLOAD_PATHS:
        return None
    return {"error_code": "JSON_REQUIRED", "error": "Send the request as JSON."}, 415
