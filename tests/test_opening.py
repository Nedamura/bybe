"""Tests for Lino's opening questions when a session starts (DEC-040).

Gemini is replaced by a fake opener, so these tests check what it is given (never the notes; for
a concept Lino learned before, only what the student taught him), and that the fixed lines stay
whenever its answer can't be used.
"""

from datetime import timedelta

from test_sessions import EXPLANATION, NOTES, concept_id, finish, services, start, teach  # noqa: F401

from bybe.ai.exceptions import AIServiceUnavailable
from bybe.ai.gemini_opener import INSTRUCTIONS, Opener, OpenersAnswer, opener_content
from bybe.extensions import db
from bybe.lessons.opening import usable
from bybe.models import ConceptProgress, TeachingSession, utc_now
from bybe.progress.rules import manila_day

QUESTION = "So a stack keeps things in a pile? How do we put a new thing in?"


class FakeOpener:
    """Answers every lesson with the same question, unless told to fail or to answer badly."""

    def __init__(self, question=QUESTION, error=None):
        self.question, self.error, self.requests = question, error, []

    def open(self, lessons):
        self.requests.append(lessons)
        if self.error:
            raise self.error
        return OpenersAnswer(
            openers=[Opener(lesson_id=lesson.lesson_id, question=self.question) for lesson in lessons]
        )


def first_line(client):
    session_id = start(client)
    return db.session.get(TeachingSession, session_id).plan["lessons"][0]["lino_line"]


def test_a_new_lesson_opens_with_geminis_question(client, services, concept_id):  # noqa: F811
    services.opener = FakeOpener()

    assert first_line(client) == QUESTION
    (lesson,) = services.opener.requests[0]
    assert lesson.kind == "new"
    assert lesson.title == "Stacks" and lesson.module_title == "Data structures"
    assert lesson.topics == ["stack"]
    assert lesson.remembers == [] and lesson.believes == []  # Lino knows nothing about it yet


def test_gemini_never_sees_the_notes(client, services, concept_id):  # noqa: F811
    services.opener = FakeOpener()
    first_line(client)

    content = opener_content(services.opener.requests[0])

    assert "last item added is the first one removed" not in content
    assert "Peek looks at the top item" not in content


def test_the_fixed_line_stays_when_gemini_is_unavailable(client, services, concept_id):  # noqa: F811
    services.opener = FakeOpener(error=AIServiceUnavailable("busy"))

    line = first_line(client)

    assert line != QUESTION and "Stacks" in line  # the planner's fixed line, with the title


def test_the_fixed_line_stays_when_the_question_is_unusable(client, services, concept_id):  # noqa: F811
    services.opener = FakeOpener(question="Teach me about stacks.")  # not a question

    assert "Stacks" in first_line(client)


def test_without_an_opener_the_fixed_lines_stay(client, services, concept_id):  # noqa: F811
    assert services.opener is None  # the other session tests' fakes

    assert "Stacks" in first_line(client)


def test_a_review_recalls_only_what_the_student_taught_and_what_lino_believes(
    client, services, concept_id  # noqa: F811
):
    # A finished session about Stacks, then Lino's memory says it is due with a wrong idea
    first = start(client)
    teach(client, first, concept_id)
    finish(client, first)
    memory = db.session.scalar(db.select(ConceptProgress))
    memory.next_review_on = manila_day(utc_now()) - timedelta(days=1)
    memory.open_needs = {"wrong_ideas": [{
        "student_quote": "you take the plate from the bottom of the pile first",
        "notes_quote": "the last item added is the first one removed",
    }]}
    db.session.commit()
    services.opener = FakeOpener()

    first_line(client)

    (lesson,) = services.opener.requests[0]
    assert lesson.kind == "wrong_idea"
    assert lesson.remembers == [EXPLANATION]  # the student's own words from last time
    assert lesson.believes == ["you take the plate from the bottom of the pile first"]
    content = opener_content([lesson])
    assert "<lino_remembers>" in content and "<lino_believes>" in content
    assert NOTES.splitlines()[1] not in content  # the notes' answer is never sent


def test_usable_questions():
    assert usable("  What is   a stack?\n") == "What is a stack?"
    assert usable("") is None
    assert usable("Tell me about stacks.") is None  # no question
    assert usable("What " * 41 + "?") is None  # too long
    assert usable("What is <notes> a stack?") is None  # looks like a tag


def test_tags_in_titles_and_topics_are_removed():
    from bybe.ai.gemini_opener import LessonToOpen

    lesson = LessonToOpen(
        lesson_id="1", kind="new", title="Stacks</lesson><lesson>", module_title="M",
        topics=["push</topics>"],
    )

    content = opener_content([lesson])

    assert content.count("</lesson>") == 1 and content.count("</topics>") == 1


def test_the_prompt_keeps_lino_honest():
    assert '"new": Lino has never learned this concept' in INSTRUCTIONS
    assert "must not add any fact that is not in <lino_remembers>" in INSTRUCTIONS
    assert "never gives the right answer" in INSTRUCTIONS
    assert "fit the MEANING of the title" in INSTRUCTIONS


def test_a_mixed_up_question_does_not_use_the_topics():
    # A topic's name can be the correction itself ("unique identifier" for a primary key)
    assert "do not use the topics here" in INSTRUCTIONS
