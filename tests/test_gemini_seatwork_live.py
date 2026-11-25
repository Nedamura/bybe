"""Live test: real Gemini writes seatwork questions and grades Lino (about 2 requests).

Run with: pytest -m gemini
"""

from pathlib import Path
from types import SimpleNamespace

import pytest
from dotenv import dotenv_values

from bybe.ai.gemini_seatwork import create_grader, create_question_writer
from bybe.config import Config
from bybe.lessons.grading import grade_session
from bybe.lessons.quotes import quote_found

pytestmark = pytest.mark.gemini

ENV_FILE = Path(__file__).resolve().parent.parent / ".env"

NOTES = (
    "Stacks\n"
    "A stack is a collection where the last item added is the first one removed.\n"
    "This rule is called last in, first out (LIFO).\n"
    "Push adds an item to the top of the stack.\n"
    "Pop removes the item at the top of the stack.\n"
    "Peek looks at the top item without removing it.\n"
    "Stacks are used for undo features and checking brackets."
)

# Explains only the main idea, so Lino should not be able to answer everything
PARTIAL = (
    "A stack is like a pile of plates in the cafeteria. The last plate you put on the pile is "
    "always the first plate you take off again, so the newest one leaves first."
)


def settings():
    values = dotenv_values(ENV_FILE)
    for name in (
        "GEMINI_QUESTION_TIMEOUT_SECONDS",
        "GEMINI_GRADE_TIMEOUT_SECONDS",
        "GEMINI_RETRY_DELAY_SECONDS",
    ):
        values[name] = getattr(Config, name)
    return values


def test_real_gemini_writes_questions_and_grades_lino_honestly():
    writer, grader = create_question_writer(settings()), create_grader(settings())
    if writer.gemini_client.sdk_client is None:
        pytest.skip("GEMINI_API_KEY and a Gemini model are not set in .env")
    concept = SimpleNamespace(id=1, title="Stacks", content=NOTES, seatwork_questions=None)
    attempt = SimpleNamespace(
        concept=concept, explanation=PARTIAL, needs={"wrong_ideas": []}, simplicity=0.8
    )

    results = grade_session([attempt], writer, grader, lambda concept: 0)

    assert 3 <= len(concept.seatwork_questions) <= 5
    assert all(quote_found(q["answer_quote"], NOTES) for q in concept.seatwork_questions)
    seatwork = results["concepts"][0]["seatwork"]
    verdicts = [item["verdict"] for item in seatwork]
    assert results["concepts"][0]["asked"] == 3
    assert "not_taught" in verdicts or "unsure" in verdicts, seatwork  # not everything was taught
    for item in seatwork:
        if item["verdict"] in ("correct", "wrong"):
            assert quote_found(item["student_quote"], PARTIAL)
    assert results["lino_summary"]
