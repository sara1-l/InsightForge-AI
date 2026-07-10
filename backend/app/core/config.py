from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

_ENV_FILE = Path(__file__).resolve().parents[2] / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=_ENV_FILE if _ENV_FILE.exists() else None,
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_env: str = "development"
    database_url: str = "postgresql+psycopg2://insightforge:insightforge@localhost:5432/insightforge"
    jwt_secret_key: str = "change-me-to-a-long-random-secret-key"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7
    refresh_cookie_secure: bool = False
    refresh_cookie_samesite: str = "lax"
    refresh_cookie_domain: str = ""
    storage_root: str = "../storage"
    cors_origins: str = "http://localhost:5173"
    max_upload_size_mb: int = 50
    allowed_upload_extensions: str = ".pdf,.docx,.txt,.csv,.xlsx,.xls"
    auth_rate_limit_per_minute: int = 20
    upload_rate_limit_per_minute: int = 20
    ocr_text_threshold: int = 50
    ocr_enabled: bool = True
    ocr_languages: str = "en"
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    embedding_dimension: int = 384
    embedding_batch_size: int = 32
    chunk_size: int = 800
    chunk_overlap: int = 120
    retrieval_top_k: int = 10
    llm_provider: str = "gemini"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.0-flash"
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    openrouter_api_key: str = ""
    openrouter_model: str = "deepseek/deepseek-chat-v3-0324"
    llm_max_output_tokens: int = 2048
    chat_retrieval_top_k: int = 10
    confidence_high_threshold: float = 0.55
    confidence_medium_threshold: float = 0.28
    confidence_refuse_threshold: float = 0.12
    knowledge_extraction_max_chars: int = 12000
    project_intelligence_max_chunks: int = 24
    project_intelligence_per_doc_k: int = 2
    discovery_max_results_per_provider: int = 8
    discovery_max_total_results: int = 40
    semantic_scholar_api_key: str = ""
    core_api_key: str = ""
    github_api_token: str = ""
    news_api_key: str = ""

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def max_upload_size_bytes(self) -> int:
        return self.max_upload_size_mb * 1024 * 1024

    @property
    def allowed_upload_extensions_list(self) -> list[str]:
        return [item.strip().lower() for item in self.allowed_upload_extensions.split(",") if item.strip()]


settings = Settings()
