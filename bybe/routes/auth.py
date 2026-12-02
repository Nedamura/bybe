"""Account endpoints (DEC-029).

POST  /api/auth/signup   create an account (and sign in)
POST  /api/auth/login    sign in
POST  /api/auth/logout   sign out
GET   /api/me            the signed-in account
PATCH /api/me            change the duck's name or colour
"""

from flask import Blueprint, current_app, request
from flask_login import current_user, login_required, login_user, logout_user
from sqlalchemy.exc import IntegrityError

from bybe.accounts import (
    check_login,
    find_user,
    hash_password,
    lino_color_problem,
    lino_name_problem,
    password_problem,
    username_problem,
)
from bybe.extensions import db
from bybe.models import User, utc_now
from bybe.progress.awards import progress_summary
from bybe.progress.rules import manila_day
from bybe.routes.pages import forget_home_visit

bp = Blueprint("auth", __name__, url_prefix="/api")


def account(user):
    """The account with its progress today, as every account endpoint returns it.

    Opening the app also checks the rank (it may start a warning or drop a tier), so this commits.
    """
    data = user.to_dict()
    data["progress"] = progress_summary(user, current_app.config, manila_day(utc_now()))
    db.session.commit()
    return data


USERNAME_TAKEN = ({"errors": {"username": "That username is taken. Try another one."}}, 409)


@bp.post("/auth/signup")
def signup():
    data = request.get_json(silent=True) or {}
    username = data.get("username")
    password = data.get("password")
    lino_name = data.get("lino_name", "Lino")
    lino_color = data.get("lino_color", "yellow")

    errors = {}
    for field, problem in (
        ("username", username_problem(username)),
        ("password", password_problem(password)),
        ("lino_name", lino_name_problem(lino_name)),
        ("lino_color", lino_color_problem(lino_color)),
    ):
        if problem:
            errors[field] = problem
    if errors:
        return {"errors": errors}, 400
    if find_user(username) is not None:
        return USERNAME_TAKEN

    user = User(
        username=username.lower(),
        password_hash=hash_password(password),
        lino_name=lino_name.strip(),
        lino_color=lino_color,
    )
    db.session.add(user)
    try:
        db.session.commit()
    except IntegrityError:  # someone took the name at the same moment
        db.session.rollback()
        return USERNAME_TAKEN
    login_user(user, remember=True)
    forget_home_visit()  # a new visit: Home fades in again
    return account(user), 201


@bp.post("/auth/login")
def login():
    data = request.get_json(silent=True) or {}
    user = check_login(data.get("username"), data.get("password"))
    if user is None:
        return {
            "error_code": "WRONG_LOGIN",
            "error": "That username and password don't match.",
        }, 401
    login_user(user, remember=True)
    forget_home_visit()  # a new visit: Home fades in again
    return account(user)


@bp.post("/auth/logout")
def logout():
    logout_user()
    forget_home_visit()
    return {"signed_in": False}


@bp.get("/me")
@login_required
def me():
    return account(current_user)


@bp.patch("/me")
@login_required
def update_me():
    data = request.get_json(silent=True) or {}
    errors = {}
    if "lino_name" in data and (problem := lino_name_problem(data["lino_name"])):
        errors["lino_name"] = problem
    if "lino_color" in data and (problem := lino_color_problem(data["lino_color"])):
        errors["lino_color"] = problem
    if errors:
        return {"errors": errors}, 400

    if "lino_name" in data:
        current_user.lino_name = data["lino_name"].strip()
    if "lino_color" in data:
        current_user.lino_color = data["lino_color"]
    db.session.commit()
    return account(current_user)
