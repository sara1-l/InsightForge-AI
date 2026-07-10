import logging
import time

from pydantic import BaseModel

from app.core.config import settings
from app.llm.base import parse_json_response
from app.llm.errors import LLMProviderError, translate_llm_error
from app.llm.types import LLMResponse

logger = logging.getLogger(__name__)


class OpenRouterProvider:
    provider_name = "openrouter"
    model_name = settings.openrouter_model

    def __init__(self) -> None:
        if not settings.openrouter_api_key:
            raise LLMProviderError(
                "OPENROUTER_API_KEY is not configured in backend/.env.",
                provider=self.provider_name,
                error_code="not_configured",
            )
        self._client = None
        self.model_name = settings.openrouter_model

    def _get_client(self):
        if self._client is None:
            from openai import OpenAI

            self._client = OpenAI(
                api_key=settings.openrouter_api_key,
                base_url="https://openrouter.ai/api/v1",
            )
        return self._client

    def generate_response(self, system_prompt: str, user_prompt: str) -> LLMResponse:
        try:
            client = self._get_client()
            started = time.perf_counter()
            response = client.chat.completions.create(
                model=self.model_name,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=0.2,
                max_tokens=settings.llm_max_output_tokens,
            )
            text = response.choices[0].message.content
            if not text:
                raise ValueError("OpenRouter returned an empty response")
            usage = getattr(response, "usage", None)
            return LLMResponse(
                content=text.strip(),
                provider=self.provider_name,
                model=self.model_name,
                input_tokens=getattr(usage, "prompt_tokens", None),
                output_tokens=getattr(usage, "completion_tokens", None),
                total_tokens=getattr(usage, "total_tokens", None),
                estimated_cost_usd=None,
                latency_ms=round((time.perf_counter() - started) * 1000, 2),
            )
        except LLMProviderError:
            raise
        except Exception as exc:
            logger.exception("OpenRouter generation failed")
            raise translate_llm_error(exc, self.provider_name) from exc

    def generate_structured_response(
        self,
        system_prompt: str,
        user_prompt: str,
        response_model: type[BaseModel],
    ) -> BaseModel:
        schema_prompt = (
            f"{system_prompt}\n\n"
            "Respond with valid JSON only, matching this schema:\n"
            f"{response_model.model_json_schema()}"
        )
        try:
            client = self._get_client()
            response = client.chat.completions.create(
                model=self.model_name,
                messages=[
                    {"role": "system", "content": schema_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=0.2,
                max_tokens=settings.llm_max_output_tokens,
                response_format={"type": "json_object"},
            )
            text = response.choices[0].message.content
            if not text:
                raise ValueError("OpenRouter returned an empty structured response")
            return parse_json_response(text, response_model)
        except LLMProviderError:
            raise
        except Exception as exc:
            logger.exception("OpenRouter structured generation failed")
            raise translate_llm_error(exc, self.provider_name) from exc
