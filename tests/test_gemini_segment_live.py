"""Optional real-Gemini splitting check. Run it with: pytest -m gemini_segment

Each run sends one request to the models in GEMINI_SEGMENT_MODEL (3.6 Flash allows 20 a day).
"""

from pathlib import Path

import pytest
from dotenv import dotenv_values

from bybe.ai.gemini_client import create_gemini_client
from bybe.ai.gemini_segmenter import AnswerCache, GeminiSegmenter
from bybe.config import Config
from bybe.importing.segmentation import join_pages

ENV_FILE = Path(__file__).resolve().parent.parent / ".env"

pytestmark = pytest.mark.gemini_segment

LECTURE = [
    "Week 4: Database Keys\nIntroduction to Database Systems",
    "Primary keys\n"
    "A primary key is a column, or a set of columns, that uniquely identifies each row in a table.\n"
    "No two rows can share the same primary key value, and a primary key can never be empty.\n"
    "For example, a Students table can use student_id as its primary key.",
    "Foreign keys\n"
    "A foreign key is a column in one table that refers to the primary key of another table.\n"
    "It links related rows, such as an Enrollments row that points to a student.\n"
    "The database rejects a foreign key value that does not match an existing primary key.",
    "Normalization\n"
    "Normalization organises tables to reduce repeated data.\n"
    "In first normal form, every column holds a single value and every row is unique.\n"
    "Splitting data into related tables avoids update anomalies.",
    "References\nElmasri, R., and Navathe, S. Fundamentals of Database Systems.",
]


def test_real_gemini_splits_a_short_lecture_into_exact_concepts():
    settings = dotenv_values(ENV_FILE)
    settings["GEMINI_TIMEOUT_SECONDS"] = Config.GEMINI_TIMEOUT_SECONDS
    settings["GEMINI_RETRY_DELAY_SECONDS"] = Config.GEMINI_RETRY_DELAY_SECONDS
    client = create_gemini_client(settings, "GEMINI_SEGMENT_MODEL")
    if client.sdk_client is None:
        pytest.skip("GEMINI_API_KEY and a Gemini model are not set in .env")
    segmenter = GeminiSegmenter(client, max_concepts=30, cache=AnswerCache(max_entries=1))

    result = segmenter.split(LECTURE)

    titles = " ".join(concept.title.lower() for concept in result.concepts)
    assert 2 <= len(result.concepts) <= 5
    assert "primary" in titles and "foreign" in titles
    assert all(concept.content in join_pages(LECTURE) for concept in result.concepts)
    assert result.suggested_title
