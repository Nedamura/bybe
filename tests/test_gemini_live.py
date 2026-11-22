"""Optional check against the real Gemini API. Run it with: pytest -m gemini"""
from pathlib import Path

import pytest
from dotenv import dotenv_values
from pydantic import BaseModel

from bybe.ai.gemini_client import create_gemini_client
from bybe.config import Config

ENV_FILE = Path(__file__).resolve().parent.parent / ".env"


class Answer(BaseModel):
    is_cs_it: bool
    reason: str


@pytest.mark.gemini
def test_real_gemini_answers_in_the_expected_shape():
    settings = dotenv_values(ENV_FILE)
    if not settings.get("GEMINI_API_KEY") or not settings.get("GEMINI_MODEL"):
        pytest.skip("GEMINI_API_KEY and GEMINI_MODEL are not set in .env")
    settings["GEMINI_TIMEOUT_SECONDS"] = Config.GEMINI_TIMEOUT_SECONDS

    client = create_gemini_client(settings)
    answer = client.generate_json(
        "Decide whether the text is about computer science or information technology.",
        "A linked list stores items in nodes that point to the next node.",
        Answer,
    )

    assert answer.is_cs_it is True
