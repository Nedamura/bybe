"""The pages students open in the browser (Phase 7, DEC-033).

Each page is a Flask template with one TypeScript file (compiled into bybe/static/js/) that calls
the JSON API. Pages that need an account send signed-out visitors to sign in.

GET /                           Home
GET /teach                      Teach: start a session, or choose what to teach
GET /teach/choose               Choose what to teach, step 1: a pool module
GET /teach/choose/<module_id>   Choose what to teach, step 2: its concepts
GET /session/<session_id>       A teaching session: its plan (the lessons come in step 7.7)
GET /library                    Library: the student's modules
GET /library/import             Import a module
GET /library/<module_id>        Module details
GET /profile                    Profile: Lino, level, rank, streak, and titles
GET /login                      Log in
GET /signup                     Create an account
"""

from datetime import UTC, date, datetime, time, timedelta
from pathlib import Path

import random

from flask import Blueprint, abort, current_app, redirect, render_template, request, session
from flask_login import current_user, login_required

from bybe.accounts import LINO_NAME_MAX_LENGTH
from bybe.extensions import db
from bybe.importing.subject_areas import SUBJECT_AREAS, area_slug
from bybe.lessons.lesson_kinds import busted_terms, latest_teach_needs
from bybe.models import StudyModule, TeachingSession, utc_now
from bybe.progress.awards import progress_summary
from bybe.progress.mastery import memory_summary, rank_summary, total_points
from bybe.progress.pool import pool_summary
from bybe.progress.rules import MANILA, level_progress, manila_day

bp = Blueprint("pages", __name__)


@bp.app_context_processor
def template_helpers():
    """Values every template can use.

    frontend_built: whether the TypeScript has been compiled, so a missing build is obvious while
        developing instead of a page that silently does nothing.
    active_pool(): the signed-in student's Active Pool, as GET /api/pool returns it. The sidebar
        calls it, so the pool is in the page from the start instead of appearing a moment later.
        It only reads; nothing is saved.
    lino_name: what the signed-in student named their duck (the project owner, 2026-12-02: the
        name is used everywhere the duck is named), or "Lino" for visitors.
    """
    built = (Path(current_app.static_folder) / "js" / "api.js").is_file()

    def active_pool():
        return pool_summary(current_user.id, current_app.config, manila_day(utc_now()))

    signed_in = current_user.is_authenticated
    return {
        "frontend_built": built,
        "active_pool": active_pool,
        "lino_name": current_user.lino_name if signed_in else "Lino",
    }


@bp.app_template_filter("as_date")
def as_date(value):
    """A date from the API's "2026-12-06" text, so a template can write it for people."""
    return date.fromisoformat(value)


# A subject area's style name, for its colour (2026-12-02): {{ module.subject_area | area_slug }}
bp.add_app_template_filter(area_slug, "area_slug")


@bp.app_template_filter("counts_text")
def counts_text(counts):
    """A pool module's counts as the sidebar shows them: "1 to fix · 3 due · 5 new", leaving out
    the zeros (screen brief 2), or "Nothing due today"."""
    parts = []
    if counts["needs_fixing"]:
        parts.append(f"{counts['needs_fixing']} to fix")
    if counts["due"]:
        parts.append(f"{counts['due']} due")
    if counts["new"]:
        parts.append(f"{counts['new']} new")
    return " · ".join(parts) if parts else "Nothing due today"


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


# Home's greeting: one picked at random each time, never the same twice in a row (2026-12-02)
GREETINGS = (
    "Hi, {name}!",
    "Welcome back, {name}!",
    "Hey there, {name}!",
    "{time_of_day}, {name}!",
    "Good to see you!",
    "Ready to teach?",
    "Quack! You're back!",
    "{duck} missed you!",
    "Let's learn something!",
    "Hello again!",
)
# Kept in the login session: whether Home has been shown this visit (it fades in only the first
# time), and the last greeting's number
HOME_SHOWN = "home_shown"
LAST_GREETING = "last_greeting"


def pick_greeting(name, duck, hour, last=None):
    """(number, greeting): a random greeting that isn't the last one shown."""
    number = random.choice([n for n in range(len(GREETINGS)) if n != last])
    time_of_day = "Good morning" if hour < 12 else "Good afternoon" if hour < 18 else "Good evening"
    return number, GREETINGS[number].format(name=name, duck=duck, time_of_day=time_of_day)


def forget_home_visit():
    """A new sign-in is a new visit: Home fades in again."""
    session.pop(HOME_SHOWN, None)
    session.pop(LAST_GREETING, None)


@bp.get("/")
@login_required
def home():
    """Home. Flask renders the greeting and Lino's memory (the rank and what he remembers,
    2026-12-02); home.ts fills in the rest. The unfinished session lets Next up say Continue for
    its module. Home fades in only the first time it is shown in a visit."""
    config = current_app.config
    today = manila_day(utc_now())
    # The same rank check as GET /api/me (it may start a warning), so it is saved
    progress = progress_summary(current_user, config, today)
    db.session.commit()
    open_session = session_to_continue()

    first_time = not session.get(HOME_SHOWN)
    session[HOME_SHOWN] = True
    hour = utc_now().replace(tzinfo=UTC).astimezone(MANILA).hour
    number, greeting = pick_greeting(
        current_user.username, current_user.lino_name, hour, session.get(LAST_GREETING)
    )
    session[LAST_GREETING] = number
    return render_template(
        "home.html",
        active_page="home",
        greeting=greeting,
        fade_in=first_time,
        mastery=progress["mastery"],
        memory=memory_summary(current_user.id, today, config),
        open_session=open_session,
        open_module_id=session_module_id(open_session),
    )


@bp.get("/library")
@login_required
def library():
    return render_template("library.html", active_page="library", subject_areas=SUBJECT_AREAS)


@bp.get("/library/import")
@login_required
def import_module():
    return render_template("import.html", active_page="library", subject_areas=SUBJECT_AREAS)


@bp.get("/library/<int:module_id>")
@login_required
def module_details(module_id):
    module = db.session.get(StudyModule, module_id)
    if module is None or module.user_id != current_user.id:
        abort(404)  # other students' modules stay hidden, as in the API
    return render_template(
        "module.html",
        active_page="library",
        module=module,
        subject_areas=SUBJECT_AREAS,
        just_saved=request.args.get("saved") == "1",
    )


@bp.get("/teach")
@login_required
def teach():
    open_session = session_to_continue()
    return render_template(
        "teach.html",
        active_page="teach",
        open_session=open_session,
        open_module_id=session_module_id(open_session),
    )


def session_module_id(teaching_session):
    """The module a session is about, so its module card can say "Continue" (DEC-037): the
    plan's module, or, for plans saved before step 7.9c, its first lesson's module."""
    if teaching_session is None:
        return None
    plan = teaching_session.plan or {}
    if plan.get("module"):
        return plan["module"]["id"]
    lessons = plan.get("lessons") or []
    return lessons[0]["module_id"] if lessons else None


def session_to_continue():
    """The student's latest unfinished session that has messages in it, or None, so Teach can
    offer to continue it. A session started but never taught is not offered: starting a new one
    is the same."""
    recent = db.session.scalars(
        db.select(TeachingSession)
        .where(TeachingSession.user_id == current_user.id, TeachingSession.finished_at.is_(None))
        .order_by(TeachingSession.id.desc())
        .limit(5)
    )
    return next((found for found in recent if found.attempts), None)


@bp.get("/teach/choose")
@login_required
def choose_module():
    return render_template("choose_module.html")


@bp.get("/teach/choose/<int:module_id>")
@login_required
def choose_concepts(module_id):
    module = db.session.get(StudyModule, module_id)
    if module is None or module.user_id != current_user.id:
        abort(404)
    return render_template("choose_concepts.html", module=module)


@bp.get("/session/<int:session_id>")
@login_required
def teaching_session(session_id):
    found = db.session.get(TeachingSession, session_id)
    if found is None or found.user_id != current_user.id:
        abort(404)  # other students' sessions stay hidden, as in the API
    progress = found.xp_award.to_dict() if found.xp_award else None
    return render_template(
        "session.html",
        teaching_session=found,
        progress=progress,
        time_spent=time_spent(found),
        report_quote=report_quote(found) if found.is_finished else None,
        lino_notes=lino_notes(found) if found.is_finished else [],
        milestones=milestone_details(found, progress),
    )


def milestone_details(teaching_session, progress):
    """Numbers for the milestone screens after the Report Card (Figma "Session milestones"):
    the level bar at the time, the rank's points now, and the streak's week.
    Only reads; nothing is saved. None for an unfinished or older session."""
    if progress is None:
        return None
    config = current_app.config
    today = manila_day(utc_now())
    finished_day = manila_day(teaching_session.finished_at)
    return {
        # Where the session left the student's level (from the XP saved with it)
        "level": level_progress(progress["total_xp"], config),
        # The rank's Mastery Points now (they are worked out from Lino's memory, never saved)
        "mastery": rank_summary(current_user, total_points(current_user.id, today, config), config),
        # The week of the day the session was finished, Monday to Sunday, with the streak's days
        # ticked: always 7 days, the same week as on the Profile
        "week": study_week(current_user, progress["streak"]["days"], finished_day),
    }


# What Lino says on the Report Card: written lines, playful and a little naive, not a summary of
# what he learned (the project owner, 2026-12-01). Picked by code, so it costs no Gemini request.
REPORT_LINES = (
    "Quack! My brain feels bigger already. Can we do this again tomorrow?",
    "Teaching a duck is hard work, and you made it look easy!",
    "I tried to write it all down, but ducks can't hold pencils. I'll just remember!",
    "Is this what being smart feels like? It's kind of tickly.",
    "I can't wait to show the other ducks everything you taught me!",
    "Every time you explain something, I get a little less confused. Quack!",
    "My head is full of new words. I think most of them are even right!",
    "Same time next time? I promise to remember... most of it!",
)
MIXED_UP_LINES = (
    "Hmm, something still feels wobbly in my head. Will you help me fix it next time?",
    "I think I mixed something up... but that's how learning works, right? Quack!",
    "Oops, a few of my feathers are in a knot. Let's untangle them next time!",
)


def report_quote(teaching_session):
    """Lino's line for a finished session's Report Card, the same every time it is opened."""
    results = teaching_session.results or {}
    mixed_up = any(concept.get("lino_believes") for concept in results.get("concepts", []))
    lines = MIXED_UP_LINES if mixed_up else REPORT_LINES
    return lines[teaching_session.id % len(lines)]


NOTES_MAX_ITEMS = 4  # per kind of note, so a concept's notes stay short


def lino_notes(teaching_session):
    """Lino's notes for the Report Card, per concept taught, from what he recorded while listening
    (no Gemini request): the topics the student explained, the important points he is still
    wondering about, and the words he didn't understand. Concepts with nothing to say are left out.
    """
    by_concept = {}
    for attempt in teaching_session.attempts:  # oldest first
        by_concept.setdefault(attempt.concept_id, []).append(attempt)
    notes = []
    for concept in (teaching_session.results or {}).get("concepts", []):
        attempts = by_concept.get(concept["concept_id"], [])
        if not attempts:
            continue
        # The topics and missing points of the latest Teach Lino message cover the conversation
        latest = latest_teach_needs(attempts)
        topics = latest.get("topics") or {}
        taught = [topic for topic, state in topics.items() if state == "explained"]
        words, seen = [], set(busted_terms(attempts))  # a busted word is understood (DEC-042)
        for attempt in attempts:  # unexplained words come from each message
            for word in (attempt.needs or {}).get("unexplained_terms", []):
                if word.casefold() not in seen:
                    seen.add(word.casefold())
                    words.append(word)
        entry = {
            "title": concept["title"],
            "taught": taught[:NOTES_MAX_ITEMS],
            "wondering": list(latest.get("missing_points") or [])[:NOTES_MAX_ITEMS],
            "words": words[:NOTES_MAX_ITEMS],
        }
        if entry["taught"] or entry["wondering"] or entry["words"]:
            notes.append(entry)
    return notes


def time_spent(teaching_session):
    """The time from starting to finishing a session as "MM:SS", for the Report Card, or None.
    A session left open and finished hours later would give a meaningless time, so none is
    shown."""
    if teaching_session.finished_at is None:
        return None
    seconds = round((teaching_session.finished_at - teaching_session.created_at).total_seconds())
    if not 0 <= seconds <= 180 * 60:
        return None
    return f"{seconds // 60:02d}:{seconds % 60:02d}"


@bp.get("/profile")
@login_required
def profile():
    config = current_app.config
    today = manila_day(utc_now())
    # The same summary as GET /api/me: opening a page of the app also checks the rank and the
    # titles (DEC-029), which may start a warning, so it is saved, as the API does
    progress = progress_summary(current_user, config, today)
    db.session.commit()
    return render_template(
        "profile.html",
        active_page="profile",
        progress=progress,
        week=study_week(current_user, progress["streak"]["days"], today),
        growth=next_growth(progress, config),
        birthday=manila_day(current_user.created_at),
        lino_name_max=LINO_NAME_MAX_LENGTH,
    )


def study_week(user, streak_days, today):
    """This week, Monday to Sunday: each day the student finished a session is studied, and the
    days the current streak covers are marked as the streak (a streak of N days ends on the last
    study day, so it covers the N days up to it). Days studied earlier in the week, before the
    streak broke, stay marked too, more faintly (the owner, 2026-12-02)."""
    monday = today - timedelta(days=today.weekday())
    in_streak = set()
    if user.last_study_day is not None and streak_days > 0:
        in_streak = {user.last_study_day - timedelta(days=back) for back in range(streak_days)}
    studied = study_days(user.id, monday, monday + timedelta(days=6)) | in_streak
    days = []
    for offset in range(7):
        day = monday + timedelta(days=offset)
        days.append({
            "day": day,
            "studied": day in studied,
            "in_streak": day in in_streak,
            "today": day == today,
        })
    return {"days": days, "studied": sum(1 for day in days if day["studied"])}


def study_days(user_id, first, last):
    """The Manila days from first to last (inclusive) on which the student finished a session."""
    # Manila midnight is 16:00 UTC the day before; finished_at is stored in UTC
    start = datetime.combine(first, time()) - MANILA.utcoffset(None)
    end = datetime.combine(last + timedelta(days=1), time()) - MANILA.utcoffset(None)
    finished = db.session.scalars(
        db.select(TeachingSession.finished_at).where(
            TeachingSession.user_id == user_id,
            TeachingSession.finished_at >= start,
            TeachingSession.finished_at < end,
        )
    )
    return {manila_day(moment) for moment in finished}


def next_growth(progress, config):
    """What Lino grows into next, and how many levels away: for "3 levels until Lino becomes a
    Young Duck" (DEC-029). None once he is an Adult Duck; the egg hatches with a session."""
    level = progress["level"]["level"]
    stage = progress["lino_stage"]
    if stage == "egg":
        return {"egg": True}
    for name, at_level in (("Young Duck", config["YOUNG_DUCK_LEVEL"]),
                           ("Adult Duck", config["ADULT_DUCK_LEVEL"])):
        if level < at_level:
            return {"egg": False, "stage": name, "levels": at_level - level}
    return None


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
