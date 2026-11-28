"""Titles per subject area (DEC-029, step 5.5b), such as "Undergraduate in Databases".

A subject area's Mastery Points are the MP of every concept in the student's modules of that area.
A title unlocks at Undergraduate (155 MP) and upgrades at Master's, Doctorate, and Professor.
Titles are never lost: below its level, a title gets a warning, becomes rusty after
TITLE_RUSTY_DAYS days in a row, and is polished as soon as the area's MP is back at its level.
Titles are checked at the same times as the rank: at finish and when the app is opened.
"""

from collections import defaultdict
from datetime import timedelta

from bybe.extensions import db
from bybe.models import Concept, ConceptProgress, StudyModule, Title
from bybe.progress.mastery import concept_points

NEW, UPGRADED, POLISHED = "new", "upgraded", "polished"


def title_name(level, area, config):
    """ "Undergraduate in Databases", or "Professor of Databases" at the top level."""
    name = config["TITLE_LEVELS"][level][0]
    return f"{name} of {area}" if name == "Professor" else f"{name} in {area}"


def level_for(points, config):
    """The highest title level these points reach, or None below Undergraduate."""
    level = None
    for index, (_, needed) in enumerate(config["TITLE_LEVELS"]):
        if points >= needed:
            level = index
    return level


def areas_of(user_id, today, config):
    """{area: {"points", "last_studied", "due"}} for every area the student has taught."""
    rows = db.session.execute(
        db.select(ConceptProgress, StudyModule.subject_area)
        .join(Concept, ConceptProgress.concept_id == Concept.id)
        .join(StudyModule, Concept.study_module_id == StudyModule.id)
        .where(ConceptProgress.user_id == user_id)
    ).all()
    areas = defaultdict(lambda: {"points": 0, "last_studied": None, "due": 0})
    for memory, area in rows:
        found = areas[area]
        found["points"] += concept_points(memory, today, config)
        if found["last_studied"] is None or memory.last_graded_on > found["last_studied"]:
            found["last_studied"] = memory.last_graded_on
        if memory.set_aside_on is None and memory.next_review_on <= today:
            found["due"] += 1  # in the pool and due: reviewing it brings the points back
    return dict(areas)


def titles_of(user_id):
    return {
        title.subject_area: title
        for title in db.session.scalars(db.select(Title).where(Title.user_id == user_id))
    }


def update_titles(user_id, today, config):
    """Earn, upgrade, warn, rust, and polish titles. Returns the moments to celebrate.

    Each moment: {"title": its name, "event": "new", "upgraded", or "polished"}.
    """
    areas = areas_of(user_id, today, config)
    titles = titles_of(user_id)
    moments = []

    for area in sorted(set(areas) | set(titles)):
        points = areas.get(area, {"points": 0})["points"]
        reached = level_for(points, config)
        title = titles.get(area)

        if title is None:
            if reached is not None:
                db.session.add(
                    Title(user_id=user_id, subject_area=area, level=reached, earned_on=today)
                )
                moments.append({"title": title_name(reached, area, config), "event": NEW})
            continue

        if reached is not None and reached >= title.level:
            if reached > title.level:
                title.level, title.earned_on = reached, today
                moments.append({"title": title_name(reached, area, config), "event": UPGRADED})
            elif title.rusty_since is not None:
                moments.append({"title": title_name(reached, area, config), "event": POLISHED})
            title.below_since = title.rusty_since = None
        elif title.rusty_since is None:
            if title.below_since is None:
                title.below_since = today  # the warning starts today
            elif (today - title.below_since).days >= config["TITLE_RUSTY_DAYS"]:
                title.rusty_since = today  # never lost, only rusty

    return moments


def polish_hint(area, due):
    """What to do to polish a title (or keep it from rusting)."""
    if due:
        concepts = "concept" if due == 1 else "concepts"
        return f"Review {due} {area} {concepts} to polish it!"
    return f"Return your {area} modules to the Active Pool to polish it!"


def titles_summary(user_id, today, config):
    """Every title, the top ones for the profile, and a hint toward the first title."""
    areas = areas_of(user_id, today, config)
    listed = []
    for area, title in titles_of(user_id).items():
        found = areas.get(area, {"points": 0, "last_studied": None, "due": 0})
        rusts_on = None
        if title.below_since is not None and title.rusty_since is None:
            rusts_on = (title.below_since + timedelta(days=config["TITLE_RUSTY_DAYS"])).isoformat()
        needs_care = title.rusty_since is not None or rusts_on is not None
        listed.append(
            {
                "title": title_name(title.level, area, config),
                "subject_area": area,
                "level": config["TITLE_LEVELS"][title.level][0],
                "mastery_points": found["points"],
                "rusty": title.rusty_since is not None,
                "rusts_on": rusts_on,
                "hint": polish_hint(area, found["due"]) if needs_care else None,
                "_order": (
                    -title.level,
                    title.rusty_since is not None,  # polished before rusty
                    -found["points"],
                    -(found["last_studied"].toordinal() if found["last_studied"] else 0),
                ),
            }
        )
    listed.sort(key=lambda item: item["_order"])
    for item in listed:
        del item["_order"]

    return {
        "shown": listed[: config["TITLES_ON_PROFILE"]],
        "all": listed,
        "next_title": None if listed else first_title_hint(areas, config),
    }


def first_title_hint(areas, config):
    """The area closest to a first title, for a student with none yet."""
    if not areas:
        return None
    area = max(areas, key=lambda name: areas[name]["points"])
    return {
        "subject_area": area,
        "mastery_points": areas[area]["points"],
        "points_needed": config["TITLE_LEVELS"][0][1],
        "title": title_name(0, area, config),
    }
