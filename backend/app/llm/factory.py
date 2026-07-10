from functools import lru_cache

from app.core.config import settings
from app.llm.anthropic import AnthropicProvider
from app.llm.base import LLMProvider
from app.llm.errors import LLMProviderError
from app.llm.gemini import GeminiProvider
from app.llm.openai_provider import OpenAIProvider
from app.llm.openrouter import OpenRouterProvider

_SUPPORTED_PROVIDERS = {
    "gemini": GeminiProvider,
    "openrouter": OpenRouterProvider,
    "openai": OpenAIProvider,
    "anthropic": AnthropicProvider,
}


def create_llm_provider() -> LLMProvider:
    provider_key = settings.llm_provider.lower().strip()
    provider_cls = _SUPPORTED_PROVIDERS.get(provider_key)
    if provider_cls is None:
        supported = ", ".join(sorted(_SUPPORTED_PROVIDERS))
        raise LLMProviderError(
            f"Unsupported LLM_PROVIDER '{settings.llm_provider}'. Supported values: {supported}.",
            provider=provider_key,
            error_code="unsupported_provider",
        )
    return provider_cls()


@lru_cache
def get_llm_provider() -> LLMProvider:
    return create_llm_provider()
