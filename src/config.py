"""
Configuration Management for AI Lead Generation Platform.

All configuration is loaded from environment variables with validation.
"""

from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ==========================================================================
    # LLM Providers
    # ==========================================================================
    openrouter_api_key: str = Field(default="", description="OpenRouter API key")
    openrouter_base_url: str = Field(
        default="https://openrouter.ai/api/v1",
        description="OpenRouter API base URL",
    )
    openrouter_model: str = Field(
        default="",
        description="OpenRouter model to use (overrides default_llm_model)",
    )
    huggingface_api_key: str = Field(default="", description="HuggingFace API key")
    default_llm_model: str = Field(
        default="anthropic/claude-3-haiku",
        description="Default LLM model to use",
    )

    # ==========================================================================
    # Database
    # ==========================================================================
    database_url: str = Field(
        default="sqlite+aiosqlite:///./leadgen.db",
        description="Database connection URL",
    )

    # ==========================================================================
    # Redis
    # ==========================================================================
    redis_url: str = Field(
        default="redis://localhost:6379/0",
        description="Redis connection URL",
    )

    # ==========================================================================
    # External APIs
    # ==========================================================================
    search_api_key: str = Field(default="", description="Search API key")
    search_api_provider: Literal["serpapi", "brave", "google"] = Field(
        default="serpapi",
        description="Search API provider",
    )
    enrichment_api_key: str = Field(default="", description="Enrichment API key")
    enrichment_api_provider: Literal["hunter", "apollo", "clearbit"] = Field(
        default="hunter",
        description="Enrichment API provider",
    )

    # ==========================================================================
    # Rate Limiting & Cost Control
    # ==========================================================================
    rate_limit_requests_per_minute: int = Field(
        default=60,
        ge=1,
        le=1000,
        description="API rate limit per minute",
    )
    max_concurrent_pipelines: int = Field(
        default=10,
        ge=1,
        le=100,
        description="Maximum concurrent pipeline executions",
    )
    max_domains_per_batch: int = Field(
        default=50,
        ge=1,
        le=500,
        description="Maximum domains per batch operation",
    )
    monthly_llm_budget_usd: float = Field(
        default=100.0,
        ge=0,
        description="Monthly LLM budget in USD",
    )
    alert_threshold_percent: int = Field(
        default=80,
        ge=0,
        le=100,
        description="Budget alert threshold percentage",
    )

    # ==========================================================================
    # Security
    # ==========================================================================
    secret_key: str = Field(
        default="dev-secret-key-change-in-production",
        min_length=16,
        description="Application secret key",
    )
    allowed_origins_str: str = Field(
        default="http://localhost:3000",
        alias="allowed_origins",
        description="CORS allowed origins (comma-separated)",
    )
    
    @property
    def allowed_origins(self) -> list[str]:
        """Parse allowed_origins_str as list."""
        return [o.strip() for o in self.allowed_origins_str.split(",") if o.strip()]

    # ==========================================================================
    # Application
    # ==========================================================================
    app_env: Literal["development", "staging", "production"] = Field(
        default="development",
        description="Application environment",
    )
    debug: bool = Field(default=True, description="Debug mode")
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = Field(
        default="INFO",
        description="Logging level",
    )
    api_host: str = Field(default="0.0.0.0", description="API host")
    api_port: int = Field(default=8000, ge=1, le=65535, description="API port")

    # ==========================================================================
    # SMTP Email (like Nodemailer)
    # ==========================================================================
    smtp_host: str = Field(default="smtp.gmail.com", description="SMTP server host")
    smtp_port: int = Field(default=587, description="SMTP server port")
    smtp_user: str = Field(default="", description="SMTP username/email")
    smtp_password: str = Field(default="", description="SMTP password or app password")
    smtp_provider: str = Field(default="gmail", description="SMTP provider: gmail, outlook, yahoo, custom")

    # ==========================================================================
    # Compliance
    # ==========================================================================
    email_sending_enabled: bool = Field(
        default=False,
        description="Enable email sending (requires human approval)",
    )
    respect_robots_txt: bool = Field(
        default=True,
        description="Respect robots.txt directives",
    )
    blocked_domains_str: str = Field(
        default="",
        alias="blocked_domains",
        description="Blocked domains (comma-separated)",
    )
    
    @property
    def blocked_domains(self) -> list[str]:
        """Parse blocked_domains_str as list."""
        if not self.blocked_domains_str:
            return []
        return [d.strip() for d in self.blocked_domains_str.split(",") if d.strip()]

    # ==========================================================================
    # Computed Properties
    # ==========================================================================
    @property
    def is_production(self) -> bool:
        """Check if running in production."""
        return self.app_env == "production"

    @property
    def has_openrouter(self) -> bool:
        """Check if OpenRouter is configured."""
        return bool(self.openrouter_api_key)

    @property
    def has_huggingface(self) -> bool:
        """Check if HuggingFace is configured."""
        return bool(self.huggingface_api_key)

    @property
    def has_llm_provider(self) -> bool:
        """Check if any LLM provider is configured."""
        return self.has_openrouter or self.has_huggingface

    def validate_llm_config(self) -> None:
        """Validate that at least one LLM provider is configured."""
        if not self.has_llm_provider:
            raise ValueError(
                "At least one LLM provider must be configured. "
                "Set OPENROUTER_API_KEY or HUGGINGFACE_API_KEY."
            )


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()


# Convenience export
settings = get_settings()
