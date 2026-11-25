"""Live tests: real Gemini listens to explanations (about 3 requests to the listening model).

Run with: pytest -m gemini
"""

from pathlib import Path
from types import SimpleNamespace

import pytest
from dotenv import dotenv_values

from bybe.ai.gemini_listener import create_lino_listener
from bybe.config import Config
from bybe.lessons.exceptions import ExplanationRejected
from bybe.lessons.listening import listen_to_explanation

pytestmark = pytest.mark.gemini

ENV_FILE = Path(__file__).resolve().parent.parent / ".env"

CONCEPT = SimpleNamespace(
    title="Stacks",
    content=(
        "Stacks\n"
        "A stack is a collection where the last item added is the first one removed.\n"
        "This rule is called last in, first out (LIFO).\n"
        "Push adds an item to the top of the stack.\n"
        "Pop removes the item at the top of the stack.\n"
        "Peek looks at the top item without removing it."
    ),
)


@pytest.fixture
def listener():
    settings = dotenv_values(ENV_FILE)
    settings["GEMINI_LISTEN_TIMEOUT_SECONDS"] = Config.GEMINI_LISTEN_TIMEOUT_SECONDS
    settings["GEMINI_RETRY_DELAY_SECONDS"] = Config.GEMINI_RETRY_DELAY_SECONDS
    listener = create_lino_listener(settings)
    if listener.gemini_client.sdk_client is None:
        pytest.skip("GEMINI_API_KEY and a Gemini model are not set in .env")
    return listener


def test_real_gemini_catches_a_wrong_idea_with_quotes_found_in_both_texts(listener):
    explanation = (
        "A stack is like a pile of plates. You put new plates on the top of the pile. "
        "When you pop, you take the plate from the bottom of the pile, so the oldest plate "
        "comes out first."
    )

    heard = listen_to_explanation(listener, CONCEPT, explanation)

    assert heard.reaction
    assert heard.needs["wrong_ideas"], heard.needs  # verified by code, not just claimed
    assert 0 <= heard.simplicity <= 1


def test_real_gemini_rejects_an_off_topic_explanation(listener):
    explanation = (
        "My favourite programming language is Python because it is easy to read. I use it for "
        "small games and scripts, and next semester I want to learn JavaScript for websites."
    )

    with pytest.raises(ExplanationRejected) as error:
        listen_to_explanation(listener, CONCEPT, explanation)

    assert error.value.error_code == "OFF_TOPIC"


def test_real_gemini_rejects_an_explanation_not_in_english(listener):
    explanation = (
        "Ang stack ay parang patong-patong na plato. Yung huling plato na nilagay mo sa ibabaw, "
        "yun din ang unang kukunin mo. Push ang tawag sa paglalagay at pop naman sa pagkuha."
    )

    with pytest.raises(ExplanationRejected) as error:
        listen_to_explanation(listener, CONCEPT, explanation)

    assert error.value.error_code == "NOT_ENGLISH"
