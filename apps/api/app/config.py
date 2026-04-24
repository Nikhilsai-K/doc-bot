"""Centralized settings loaded from environment variables.

All configuration lives here. No os.getenv scattered across the codebase.
"""

from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    environment: Literal["development", "staging", "production"] = "development"
    app_base_url: str = "http://localhost:3000"
    api_base_url: str = "http://localhost:8000"
    log_level: str = "INFO"

    # Clerk
    clerk_secret_key: str = "sk_test_changeme"
    clerk_publishable_key: str = "pk_test_changeme"
    clerk_jwt_issuer: str = "https://example.clerk.accounts.dev"
    clerk_jwks_url: str = "https://example.clerk.accounts.dev/.well-known/jwks.json"
    clerk_webhook_signing_secret: str = "whsec_changeme"

    # Database
    database_url: str = "postgresql+asyncpg://linguadoc:linguadoc@localhost:5432/linguadoc"
    database_url_sync: str = "postgresql://linguadoc:linguadoc@localhost:5432/linguadoc"
    db_pool_size: int = 10
    db_max_overflow: int = 20

    # Redis
    redis_url: str = "redis://localhost:6379/0"
    celery_broker_url: str = "redis://localhost:6379/1"
    celery_result_backend: str = "redis://localhost:6379/2"

    # Qdrant
    qdrant_url: str = "http://localhost:6333"
    qdrant_api_key: str = ""
    qdrant_collection: str = "linguadoc_chunks"

    # S3 / MinIO
    s3_endpoint_url: str | None = "http://localhost:9000"
    s3_access_key: str = "minioadmin"
    s3_secret_key: str = "minioadmin"
    s3_bucket: str = "linguadoc-docs"
    s3_region: str = "us-east-1"

    # Anthropic
    anthropic_api_key: str = "sk-ant-changeme"
    anthropic_chat_model: str = "claude-sonnet-4-5"
    anthropic_fast_model: str = "claude-haiku-4-5"

    # Voyage
    voyage_api_key: str = "pa-changeme"
    voyage_model: str = "voyage-3"
    voyage_batch_size: int = 128

    # Cohere
    cohere_api_key: str = "changeme"
    cohere_rerank_model: str = "rerank-multilingual-v3.0"

    # Mistral OCR
    mistral_api_key: str = "changeme"
    mistral_ocr_model: str = "mistral-ocr-latest"

    # Langfuse
    langfuse_public_key: str = "pk-lf-changeme"
    langfuse_secret_key: str = "sk-lf-changeme"
    langfuse_host: str = "http://localhost:3100"

    # Stripe
    stripe_secret_key: str = "sk_test_changeme"
    stripe_webhook_secret: str = "whsec_changeme"
    stripe_price_pro_monthly: str = "price_changeme"
    stripe_price_teams_monthly: str = "price_changeme"

    # Observability
    sentry_dsn: str | None = None

    # Rate limits / retention
    free_daily_document_limit: int = Field(20, ge=1)
    pro_daily_document_limit: int = Field(1000, ge=1)
    free_ocr_page_limit: int = Field(10, ge=1)
    ephemeral_retention_seconds: int = Field(3600, ge=60)

    # CORS
    extension_allowed_origins: str = "chrome-extension://*,moz-extension://*"
    web_allowed_origins: str = "http://localhost:3000,https://linguadoc.app"

    # Chunking
    chunk_target_tokens: int = 400
    chunk_overlap_tokens: int = 60

    @property
    def is_production(self) -> bool:
        return self.environment == "production"

    @property
    def cors_origins(self) -> list[str]:
        web = [o.strip() for o in self.web_allowed_origins.split(",") if o.strip()]
        ext = [o.strip() for o in self.extension_allowed_origins.split(",") if o.strip()]
        return web + ext


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
