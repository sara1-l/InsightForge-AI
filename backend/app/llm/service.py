from pydantic import BaseModel

from app.core.config import settings
from app.llm.errors import LLMProviderError
from app.llm.factory import get_llm_provider
from app.llm.types import LLMResponse


class LLMService:
    """Provider-agnostic LLM facade used by the RAG chat pipeline."""

    def generate_response(self, system_prompt: str, user_prompt: str) -> str:
        return self.generate_response_with_metadata(system_prompt, user_prompt).content

    def generate_response_with_metadata(
        self, system_prompt: str, user_prompt: str
    ) -> LLMResponse:
        provider = get_llm_provider()
        try:
            return provider.generate_response(system_prompt, user_prompt)
        except LLMProviderError:
            raise
        except Exception as exc:
            from app.llm.errors import translate_llm_error

            raise translate_llm_error(exc, provider.provider_name) from exc

    def generate_structured_response(
        self,
        system_prompt: str,
        user_prompt: str,
        response_model: type[BaseModel],
    ) -> BaseModel:
        provider = get_llm_provider()
        try:
            return provider.generate_structured_response(
                system_prompt, user_prompt, response_model
            )
        except LLMProviderError:
            raise
        except Exception as exc:
            from app.llm.errors import translate_llm_error

            raise translate_llm_error(exc, provider.provider_name) from exc

    def test_connection(self) -> dict[str, str]:
        provider = get_llm_provider()
        response: LLMResponse = self.generate_response_with_metadata(
            "You are a connectivity test for InsightForge AI.",
            "Reply with exactly: InsightForge LLM OK",
        )
        return {
            "provider": provider.provider_name,
            "model": provider.model_name,
            "status": "success",
            "message": response.content[:200],
        }

    def get_active_config(self) -> dict[str, str]:
        provider = get_llm_provider()
        return {
            "provider": provider.provider_name,
            "model": provider.model_name,
            "configured_provider": settings.llm_provider,
        }


llm_service = LLMService()
