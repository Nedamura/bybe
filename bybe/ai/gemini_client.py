import logging
import time

from google import genai
from google.genai import errors, types
from pydantic import ValidationError

from bybe.ai.exceptions import AIServiceUnavailable

logger = logging.getLogger(__name__)

# Out of quota (429) or overloaded (503): another model may still answer (DEC-023)
TRY_NEXT_MODEL_CODES = (429, 503)
# Overloaded (503) often passes within seconds, so the same model is tried once more (DEC-028)
BUSY_CODE = 503


class GeminiClient:
    """Sends a request to Gemini and returns its answer, checked against an expected shape.

    models lists the models to try, in order. A model that is busy (503) is tried once more after
    a short pause. The next model is tried only when one is out of quota (429) or still busy; any
    other failure stops straight away (DEC-023, amended by DEC-028).
    """

    def __init__(self, sdk_client, models, retry_delay_seconds=0, sleep=time.sleep):
        self.sdk_client = sdk_client  # None when Gemini is not set up
        self.models = models
        self.retry_delay_seconds = retry_delay_seconds
        self.sleep = sleep  # tests pass a function that does not really wait

    def generate_json(self, instructions, content, answer_shape):
        """Return an answer_shape object, or raise AIServiceUnavailable."""
        if self.sdk_client is None or not self.models:
            raise AIServiceUnavailable("Gemini is not set up.")

        for model in self.models:
            try:
                response = self.send_with_one_retry(model, instructions, content, answer_shape)
            except Exception as error:
                if is_busy_or_out_of_quota(error):
                    logger.warning("Gemini model %s is busy or out of quota: %s", model, error)
                    continue
                logger.warning("Gemini request to %s failed: %s", model, error)
                raise AIServiceUnavailable("Gemini request failed.") from error

            logger.info("Gemini model %s answered.", model)
            return read_answer(response, answer_shape)

        raise AIServiceUnavailable("Every Gemini model was busy or out of quota.")

    def send_with_one_retry(self, model, instructions, content, answer_shape):
        """Send one request to one model. If the model is busy (503), wait and try it once more."""
        try:
            return self.send(model, instructions, content, answer_shape)
        except Exception as error:
            if not is_busy(error):
                raise
            logger.warning(
                "Gemini model %s is busy; trying it once more in %s seconds.",
                model,
                self.retry_delay_seconds,
            )
        self.sleep(self.retry_delay_seconds)
        return self.send(model, instructions, content, answer_shape)

    def send(self, model, instructions, content, answer_shape):
        """Send one request to one model."""
        return self.sdk_client.models.generate_content(
            model=model,
            contents=content,
            config=types.GenerateContentConfig(
                system_instruction=instructions,
                response_mime_type="application/json",
                response_schema=answer_shape,
                temperature=0,
            ),
        )


def is_busy(error):
    """Is this an "overloaded, try again soon" failure (503)?"""
    return isinstance(error, errors.APIError) and error.code == BUSY_CODE


def is_busy_or_out_of_quota(error):
    """Is this a failure where trying another model makes sense?"""
    return isinstance(error, errors.APIError) and error.code in TRY_NEXT_MODEL_CODES


def read_answer(response, answer_shape):
    """Check Gemini's reply against the answer shape, or raise AIServiceUnavailable."""
    try:
        return answer_shape.model_validate_json(response.text or "")
    except ValidationError as error:
        logger.warning("Gemini gave an answer in the wrong shape: %s", error)
        raise AIServiceUnavailable("Gemini gave an answer in the wrong shape.") from error


def read_models(setting):
    """Turn a setting like "model-a, model-b" into ["model-a", "model-b"]."""
    return [name.strip() for name in (setting or "").split(",") if name.strip()]


def create_gemini_client(config, model_setting, timeout_setting="GEMINI_TIMEOUT_SECONDS"):
    """Build a GeminiClient for one task, such as model_setting="GEMINI_SEGMENT_MODEL".

    A task whose setting is empty uses GEMINI_MODEL. Without a key or any model, Gemini is
    unavailable. timeout_setting names the task's timeout, such as
    "GEMINI_LISTEN_TIMEOUT_SECONDS"; importing tasks use GEMINI_TIMEOUT_SECONDS.
    """
    models = read_models(config.get(model_setting)) or read_models(config.get("GEMINI_MODEL"))
    api_key = config.get("GEMINI_API_KEY")
    if not api_key or not models:
        return GeminiClient(sdk_client=None, models=models)

    timeout_ms = config[timeout_setting] * 1000
    sdk_client = genai.Client(
        api_key=api_key,
        http_options=types.HttpOptions(timeout=timeout_ms),
    )
    return GeminiClient(
        sdk_client=sdk_client,
        models=models,
        retry_delay_seconds=config["GEMINI_RETRY_DELAY_SECONDS"],
    )
