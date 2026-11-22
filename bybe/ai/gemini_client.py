import logging

from google import genai
from google.genai import types
from pydantic import ValidationError

from bybe.ai.exceptions import AIServiceUnavailable

logger = logging.getLogger(__name__)


class GeminiClient:
    """Sends a request to Gemini and returns its answer, checked against an expected shape."""

    def __init__(self, sdk_client, model):
        self.sdk_client = sdk_client  # None when Gemini is not set up
        self.model = model

    def generate_json(self, instructions, content, answer_shape):
        """Return an answer_shape object, or raise AIServiceUnavailable."""
        if self.sdk_client is None:
            raise AIServiceUnavailable("Gemini is not set up.")

        try:
            response = self.sdk_client.models.generate_content(
                model=self.model,
                contents=content,
                config=types.GenerateContentConfig(
                    system_instruction=instructions,
                    response_mime_type="application/json",
                    response_schema=answer_shape,
                    temperature=0,
                ),
            )
        except Exception as error:
            logger.warning("Gemini request failed: %s", error)
            raise AIServiceUnavailable("Gemini request failed.") from error

        try:
            return answer_shape.model_validate_json(response.text or "")
        except ValidationError as error:
            logger.warning("Gemini gave an answer in the wrong shape: %s", error)
            raise AIServiceUnavailable("Gemini gave an answer in the wrong shape.") from error


def create_gemini_client(config):
    """Build a GeminiClient from the app settings. Without a key or model, Gemini is unavailable."""
    api_key = config.get("GEMINI_API_KEY")
    model = config.get("GEMINI_MODEL")
    if not api_key or not model:
        return GeminiClient(sdk_client=None, model=model)

    timeout_ms = config["GEMINI_TIMEOUT_SECONDS"] * 1000
    sdk_client = genai.Client(
        api_key=api_key,
        http_options=types.HttpOptions(timeout=timeout_ms),
    )
    return GeminiClient(sdk_client=sdk_client, model=model)
