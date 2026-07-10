import logging
import time

from pydantic import BaseModel

from app.core.config import settings
from app.llm.base import parse_json_response
from app.llm.errors import LLMProviderError, translate_llm_error
from app.llm.types import LLMResponse

logger = logging.getLogger(__name__)


class GeminiProvider:
    provider_name = "gemini"
    model_name = settings.gemini_model

    def __init__(self) -> None:
        if not settings.gemini_api_key:
            raise LLMProviderError(
                "GEMINI_API_KEY is not configured in backend/.env.",
                provider=self.provider_name,
                error_code="not_configured",
            )
        self._client = None
        self.model_name = settings.gemini_model

    def _get_client(self):
        if self._client is None:
            from google import genai

            self._client = genai.Client(api_key=settings.gemini_api_key)
        return self._client

    def generate_response(self, system_prompt: str, user_prompt: str) -> LLMResponse:
        try:
            client = self._get_client()
            started = time.perf_counter()
            response = client.models.generate_content(
                model=self.model_name,
                contents=user_prompt,
                config={
                    "system_instruction": system_prompt,
                    "temperature": 0.2,
                    "max_output_tokens": settings.llm_max_output_tokens,
                },
            )
            text = response.text
            if not text:
                raise ValueError("Gemini returned an empty response")
            usage = getattr(response, "usage_metadata", None)
            return LLMResponse(
                content=text.strip(),
                provider=self.provider_name,
                model=self.model_name,
                input_tokens=getattr(usage, "prompt_token_count", None),
                output_tokens=getattr(usage, "candidates_token_count", None),
                total_tokens=getattr(usage, "total_token_count", None),
                estimated_cost_usd=None,
                latency_ms=round((time.perf_counter() - started) * 1000, 2),
            )
        except LLMProviderError:
            raise
        except Exception as exc:
            logger.exception("Gemini generation failed")
            raise translate_llm_error(exc, self.provider_name) from exc

    def generate_structured_response(
        self,
        system_prompt: str,
        user_prompt: str,
        response_model: type[BaseModel],
    ) -> BaseModel:
        try:
            client = self._get_client()
            response = client.models.generate_content(
                model=self.model_name,
                contents=user_prompt,
                config={
                    "system_instruction": system_prompt,
                    "temperature": 0.2,
                    "max_output_tokens": settings.llm_max_output_tokens,
                    "response_mime_type": "application/json",
                    "response_schema": response_model.model_json_schema(),
                },
            )
            text = response.text
            if not text:
                raise ValueError("Gemini returned an empty structured response")
            return parse_json_response(text, response_model)
        except LLMProviderError:
            raise
        except Exception as exc:
            logger.exception("Gemini structured generation failed")
            raise translate_llm_error(exc, self.provider_name) from exc
