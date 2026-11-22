from types import SimpleNamespace

import pytest
from google.genai import errors
from pydantic import BaseModel

from bybe.ai.exceptions import AIServiceUnavailable
from bybe.ai.gemini_client import GeminiClient, create_gemini_client


class Answer(BaseModel):
    """A small answer shape used only by these tests."""

    is_cs_it: bool
    reason: str


class FakeModels:
    """Stands in for the SDK's client.models, so tests never call the real Gemini."""

    def __init__(self, reply=None, error=None):
        self.reply = reply
        self.error = error
        self.calls = []

    def generate_content(self, **request):
        self.calls.append(request)
        if self.error:
            raise self.error
        return SimpleNamespace(text=self.reply)


def make_client(reply=None, error=None):
    fake_sdk = SimpleNamespace(models=FakeModels(reply=reply, error=error))
    return GeminiClient(sdk_client=fake_sdk, model="test-model")


def ask(client):
    return client.generate_json("Classify the text.", "Some study material.", Answer)


def test_returns_checked_answer():
    client = make_client(reply='{"is_cs_it": true, "reason": "It explains SQL."}')

    answer = ask(client)

    assert answer.is_cs_it is True
    assert answer.reason == "It explains SQL."


def test_sends_model_instructions_and_json_request():
    client = make_client(reply='{"is_cs_it": false, "reason": "Cooking."}')

    ask(client)

    request = client.sdk_client.models.calls[0]
    assert request["model"] == "test-model"
    assert request["contents"] == "Some study material."
    assert request["config"].system_instruction == "Classify the text."
    assert request["config"].response_mime_type == "application/json"


def test_unconfigured_client_is_unavailable():
    client = GeminiClient(sdk_client=None, model=None)

    with pytest.raises(AIServiceUnavailable):
        ask(client)


def test_rate_limit_is_unavailable():
    quota_error = errors.ClientError(429, {"error": {"message": "Quota exceeded"}})
    client = make_client(error=quota_error)

    with pytest.raises(AIServiceUnavailable):
        ask(client)


def test_timeout_is_unavailable():
    client = make_client(error=TimeoutError("timed out"))

    with pytest.raises(AIServiceUnavailable):
        ask(client)


@pytest.mark.parametrize(
    "reply",
    [
        None,
        "not json at all",
        '{"is_cs_it": "maybe", "reason": "Unsure."}',
        '{"reason": "The yes/no answer is missing."}',
    ],
)
def test_bad_answer_is_unavailable(reply):
    client = make_client(reply=reply)

    with pytest.raises(AIServiceUnavailable):
        ask(client)


def test_create_without_key_is_unavailable():
    settings = {"GEMINI_API_KEY": None, "GEMINI_MODEL": "test-model", "GEMINI_TIMEOUT_SECONDS": 30}

    client = create_gemini_client(settings)

    assert client.sdk_client is None


def test_create_with_key_and_model_builds_sdk_client():
    settings = {"GEMINI_API_KEY": "fake-key", "GEMINI_MODEL": "test-model", "GEMINI_TIMEOUT_SECONDS": 30}

    client = create_gemini_client(settings)

    assert client.sdk_client is not None
    assert client.model == "test-model"
