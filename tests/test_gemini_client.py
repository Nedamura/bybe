import logging
from types import SimpleNamespace

import pytest
from google.genai import errors
from pydantic import BaseModel

from bybe.ai import gemini_client
from bybe.ai.exceptions import AIServiceUnavailable
from bybe.ai.gemini_client import GeminiClient, create_gemini_client

GOOD_REPLY = '{"is_cs_it": true, "reason": "It explains SQL."}'


class Answer(BaseModel):
    """A small answer shape used only by these tests."""

    is_cs_it: bool
    reason: str


class FakeModels:
    """Stands in for the SDK's client.models.

    results maps each model to a reply or an error, given every time that model is asked, or to
    a list of them, given one per request in order.
    """

    def __init__(self, results):
        self.results = {model: result for model, result in results.items()}
        self.calls = []

    def generate_content(self, **request):
        self.calls.append(request)
        result = self.results[request["model"]]
        if isinstance(result, list):
            result = result.pop(0)
        if isinstance(result, Exception):
            raise result
        return SimpleNamespace(text=result)


RETRY_DELAY = 3


def make_client(results):
    """A client whose models are the keys of results, tried in that order.

    Its pauses are recorded in client.pauses instead of really waiting.
    """
    fake_sdk = SimpleNamespace(models=FakeModels(results))
    pauses = []
    client = GeminiClient(
        sdk_client=fake_sdk,
        models=list(results),
        retry_delay_seconds=RETRY_DELAY,
        sleep=pauses.append,
    )
    client.pauses = pauses
    return client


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


def test_tries_a_busy_model_once_more_after_a_pause():
    client = make_client({"first": [busy(), GOOD_REPLY], "second": GOOD_REPLY})

    answer = ask(client)

    assert answer.is_cs_it is True
    assert models_tried(client) == ["first", "first"]
    assert client.pauses == [RETRY_DELAY]


def test_moves_to_the_next_model_when_one_is_still_busy():
    client = make_client({"first": [busy(), busy()], "second": GOOD_REPLY})

    answer = ask(client)

    assert answer.is_cs_it is True
    assert models_tried(client) == ["first", "first", "second"]
    assert client.pauses == [RETRY_DELAY]


def test_moves_to_the_next_model_without_waiting_when_one_is_out_of_quota():
    client = make_client({"first": out_of_quota(), "second": GOOD_REPLY})

    answer = ask(client)

    assert answer.is_cs_it is True
    assert models_tried(client) == ["first", "second"]
    assert client.pauses == []  # waiting does not bring the quota back


def test_a_busy_model_that_is_out_of_quota_on_the_retry_moves_on():
    client = make_client({"first": [busy(), out_of_quota()], "second": GOOD_REPLY})

    ask(client)

    assert models_tried(client) == ["first", "first", "second"]


def test_other_failures_on_the_retry_stop_without_trying_another_model():
    client = make_client({"first": [busy(), TimeoutError("timed out")], "second": GOOD_REPLY})

    with pytest.raises(AIServiceUnavailable):
        ask(client)

    assert models_tried(client) == ["first", "first"]


def test_a_bad_answer_on_the_retry_is_unavailable():
    client = make_client({"first": [busy(), "not json at all"], "second": GOOD_REPLY})

    with pytest.raises(AIServiceUnavailable):
        ask(client)

    assert models_tried(client) == ["first", "first"]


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
    assert client.pauses == []  # only a busy model is tried again


def test_unavailable_when_every_model_is_busy_or_out_of_quota():
    client = make_client({"first": busy(), "second": out_of_quota()})

    with pytest.raises(AIServiceUnavailable):
        ask(client)

    assert models_tried(client) == ["first", "first", "second"]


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

    assert "first is busy; trying it once more in 3 seconds" in caplog.text
    assert "first is busy or out of quota" in caplog.text
    assert "second answered" in caplog.text


def settings(**overrides):
    values = {
        "GEMINI_API_KEY": "fake-key",
        "GEMINI_MODEL": "fallback-model",
        "GEMINI_TIMEOUT_SECONDS": 60,
        "GEMINI_LISTEN_TIMEOUT_SECONDS": 20,
        "GEMINI_RETRY_DELAY_SECONDS": 3,
    }
    values.update(overrides)
    return values


@pytest.fixture
def sdk_options(monkeypatch):
    """Replace the real SDK client so the options it is created with can be checked."""
    created = []

    def fake_sdk_client(**options):
        created.append(options)
        return SimpleNamespace(models=None)

    monkeypatch.setattr(gemini_client.genai, "Client", fake_sdk_client)
    return created


def test_importing_tasks_use_the_default_timeout(sdk_options):
    create_gemini_client(settings(), "GEMINI_SEGMENT_MODEL")

    assert sdk_options[0]["http_options"].timeout == 60_000  # milliseconds


def test_a_task_can_use_its_own_timeout(sdk_options):
    create_gemini_client(settings(), "GEMINI_LISTEN_MODEL", "GEMINI_LISTEN_TIMEOUT_SECONDS")

    assert sdk_options[0]["http_options"].timeout == 20_000


def test_create_reads_the_retry_pause(sdk_options):
    client = create_gemini_client(settings(), "GEMINI_LISTEN_MODEL")

    assert client.retry_delay_seconds == 3


def test_lesson_tasks_use_gemini_model_when_their_setting_is_empty(sdk_options):
    client = create_gemini_client(settings(GEMINI_LISTEN_MODEL=None), "GEMINI_LISTEN_MODEL")

    assert client.models == ["fallback-model"]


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
