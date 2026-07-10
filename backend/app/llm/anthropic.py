from app.llm.errors import LLMProviderError


class AnthropicProvider:
    """Future-ready Anthropic provider placeholder."""

    provider_name = "anthropic"

    def __init__(self) -> None:
        raise LLMProviderError(
            "Anthropic provider is not implemented yet. Use LLM_PROVIDER=gemini or openrouter.",
            provider=self.provider_name,
            error_code="not_implemented",
        )

    @property
    def model_name(self) -> str:
        return "anthropic-not-configured"

    def generate_response(self, system_prompt: str, user_prompt: str):
        raise LLMProviderError(
            "Anthropic provider is not implemented yet.",
            provider=self.provider_name,
            error_code="not_implemented",
        )

    def generate_structured_response(self, system_prompt: str, user_prompt: str, response_model):
        raise LLMProviderError(
            "Anthropic provider is not implemented yet.",
            provider=self.provider_name,
            error_code="not_implemented",
        )
