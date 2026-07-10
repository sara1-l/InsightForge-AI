from app.llm.errors import LLMProviderError, translate_llm_error


def test_translate_insufficient_credits_error():
    error = translate_llm_error(
        Exception("402 This request requires more credits, or fewer max_tokens"),
        "openrouter",
    )
    assert error.error_code == "insufficient_credits"
    assert "credits" in error.user_message.lower()


def test_translate_rate_limit_error():
    error = translate_llm_error(Exception("429 too many requests rate limited"), "gemini")
    assert error.error_code == "rate_limit"
    assert "rate limit" in error.user_message.lower()


def test_translate_invalid_api_key_error():
    error = translate_llm_error(Exception("401 Unauthorized invalid api key"), "openrouter")
    assert error.error_code == "invalid_api_key"
    assert "openrouter" in error.user_message.lower()


def test_translate_provider_unavailable_error():
    error = translate_llm_error(Exception("503 Service Unavailable"), "gemini")
    assert error.error_code == "provider_unavailable"


def test_unsupported_provider_raises_friendly_error(monkeypatch):
    from app.core.config import settings
    from app.llm.errors import LLMProviderError
    from app.llm.factory import create_llm_provider

    monkeypatch.setattr(settings, "llm_provider", "unknown-provider")
    try:
        create_llm_provider()
        raise AssertionError("Expected LLMProviderError")
    except LLMProviderError as exc:
        assert exc.error_code == "unsupported_provider"


def test_llm_test_endpoint(client, auth_headers):
    response = client.post("/api/v1/llm/test", headers=auth_headers)
    assert response.status_code == 200
    payload = response.json()
    assert payload["provider"] == "fake"
    assert payload["model"] == "fake-model"
    assert payload["status"] == "success"
