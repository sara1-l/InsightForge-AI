class LLMProviderError(Exception):
    """Raised when an LLM provider fails; includes a user-safe message."""

    def __init__(
        self,
        user_message: str,
        *,
        provider: str,
        error_code: str = "llm_error",
        cause: Exception | None = None,
    ) -> None:
        self.user_message = user_message
        self.provider = provider
        self.error_code = error_code
        super().__init__(user_message)
        self.__cause__ = cause


def translate_llm_error(exc: Exception, provider: str) -> LLMProviderError:
    message = str(exc).lower()
    type_name = type(exc).__name__.lower()

    if any(
        token in message
        for token in (
            "402",
            "insufficient credits",
            "requires more credits",
            "payment required",
            "quota exceeded",
            "billing",
        )
    ):
        return LLMProviderError(
            "Your AI provider account has insufficient credits or quota. "
            "Add credits, lower LLM_MAX_OUTPUT_TOKENS in backend/.env, or switch LLM_PROVIDER.",
            provider=provider,
            error_code="insufficient_credits",
            cause=exc,
        )

    if any(
        token in message
        for token in ("429", "rate limit", "resource_exhausted", "too many requests")
    ):
        return LLMProviderError(
            "The AI provider rate limit has been exceeded. "
            "Try again later, pick a different model, or switch LLM_PROVIDER in backend/.env.",
            provider=provider,
            error_code="rate_limit",
            cause=exc,
        )

    if any(
        token in message
        for token in (
            "401",
            "403",
            "invalid api key",
            "incorrect api key",
            "authentication",
            "permission denied",
            "unauthorized",
        )
    ):
        return LLMProviderError(
            f"The {provider} API key is invalid or not authorized. "
            "Check GEMINI_API_KEY or OPENROUTER_API_KEY in backend/.env.",
            provider=provider,
            error_code="invalid_api_key",
            cause=exc,
        )

    if any(token in message for token in ("503", "502", "504", "unavailable", "overloaded")):
        return LLMProviderError(
            f"The {provider} service is temporarily unavailable. Please try again shortly.",
            provider=provider,
            error_code="provider_unavailable",
            cause=exc,
        )

    if "timeout" in message or "timed out" in type_name:
        return LLMProviderError(
            f"The {provider} request timed out. Please try again.",
            provider=provider,
            error_code="timeout",
            cause=exc,
        )

    if "not configured" in message or "api_key" in message:
        return LLMProviderError(
            f"The {provider} provider is not configured. Set the required API key in backend/.env.",
            provider=provider,
            error_code="not_configured",
            cause=exc,
        )

    return LLMProviderError(
        f"AI generation failed via {provider}. Please try again or switch providers.",
        provider=provider,
        error_code="llm_error",
        cause=exc,
    )
