import logging
from types import SimpleNamespace

import pytest
from google.genai import errors
from pydantic import BaseModel

from bybe.ai.exceptions import AIServiceUnavailable
from bybe.ai.gemini_client import GeminiClient, create_gemini_client

GOOD_REPLY = '{"is_cs_it": true, "reason": "It explains SQL."}'


class Answer(BaseModel):
    """A small answer shape used only by these tests."""

    is_cs_it: bool
    reason: str


class FakeModels:
    """Stands in for the SDK's client.models. results maps each model to a reply or an error."""

    def __init__(self, results):
        self.results = results
        self.calls = []

    def generate_content(self, **request):
        self.calls.append(request)
        result = self.results[request["model"]]
        if isinstance(result, Exception):
            raise result
        return SimpleNamespace(text=result)


def make_client(results):
    """A client whose models are the keys of results, tried in that order."""
    fake_sdk = SimpleNamespace(models=FakeModels(results))
    return GeminiClient(sdk_client=fake_sdk, models=list(results))


def models_tried(client):
    return [request["model"] for request in client.sdk_client.models.calls]


def ask(client):
    return client.generate_json("Classify the text.", "Some study material.", Answer)


def busy():
    return errors.ServerError(503, {"error": {"message": "High demand"}})


def out_of_quota():
    return errors.ClientError(429, {"error": {"message": "Quota exceeded"}})


def test_returns_checked_answer():
    client = make_client({"test-model": GOOD_REPLY})

    answer = ask(client)

    assert answer.is_cs_it is True
    assert answer.reason == "It explains SQL."


def test_sends_model_instructions_and_json_request():
    client = make_client({"test-model": GOOD_REPLY})

    ask(client)

    request = client.sdk_client.models.calls[0]
    assert request["model"] == "test-model"
    assert request["contents"] == "Some study material."
    assert request["config"].system_instruction == "Classify the text."
    assert request["config"].response_mime_type == "application/json"


def test_unconfigured_client_is_unavailable():
    client = GeminiClient(sdk_client=None, models=[])

    with pytest.raises(AIServiceUnavailable):
        ask(client)


@pytest.mark.parametrize("error", [busy(), out_of_quota()], ids=["503-busy", "429-quota"])
def test_moves_to_the_next_model_when_one_is_busy_or_out_of_quota(error):
    client = make_client({"first": error, "second": GOOD_REPLY})

    answer = ask(client)

    assert answer.is_cs_it is True
    assert models_tried(client) == ["first", "second"]


@pytest.mark.parametrize(
    "error",
    [
        TimeoutError("timed out"),
        errors.ServerError(500, {"error": {"message": "Internal error"}}),
        errors.ClientError(400, {"error": {"message": "Bad request"}}),
    ],
    ids=["timeout", "500-server-error", "400-bad-request"],
)
def test_other_failures_stop_without_trying_another_model(error):
    client = make_client({"first": error, "second": GOOD_REPLY})

    with pytest.raises(AIServiceUnavailable):
        ask(client)

    assert models_tried(client) == ["first"]


def test_unavailable_when_every_model_is_busy_or_out_of_quota():
    client = make_client({"first": busy(), "second": out_of_quota()})

    with pytest.raises(AIServiceUnavailable):
        ask(client)

    assert models_tried(client) == ["first", "second"]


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
    client = make_client({"test-model": reply})

    with pytest.raises(AIServiceUnavailable):
        ask(client)


def test_bad_answer_does_not_try_another_model():
    client = make_client({"first": "not json at all", "second": GOOD_REPLY})

    with pytest.raises(AIServiceUnavailable):
        ask(client)

    assert models_tried(client) == ["first"]


def test_logs_which_model_answered(caplog):
    client = make_client({"first": busy(), "second": GOOD_REPLY})

    with caplog.at_level(logging.INFO, logger="bybe.ai.gemini_client"):
        ask(client)

    assert "first is busy or out of quota" in caplog.text
    assert "second answered" in caplog.text


def settings(**overrides):
    values = {
        "GEMINI_API_KEY": "fake-key",
        "GEMINI_MODEL": "fallback-model",
        "GEMINI_TIMEOUT_SECONDS": 60,
    }
    values.update(overrides)
    return values


def test_create_reads_the_task_model_list_in_order():
    client = create_gemini_client(
        settings(GEMINI_SEGMENT_MODEL="model-a, model-b"), "GEMINI_SEGMENT_MODEL"
    )

    assert client.sdk_client is not None
    assert client.models == ["model-a", "model-b"]


def test_create_uses_gemini_model_when_the_task_setting_is_empty():
    client = create_gemini_client(settings(GEMINI_SEGMENT_MODEL=""), "GEMINI_SEGMENT_MODEL")

    assert client.models == ["fallback-model"]


def test_create_without_key_is_unavailable():
    client = create_gemini_client(settings(GEMINI_API_KEY=None), "GEMINI_DOMAIN_MODEL")

    assert client.sdk_client is None


def test_create_without_any_model_is_unavailable():
    client = create_gemini_client(settings(GEMINI_MODEL=None), "GEMINI_DOMAIN_MODEL")

    assert client.sdk_client is None
