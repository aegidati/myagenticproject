"""Centralized application settings loaded from environment variables."""

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class DatabaseSettings(BaseSettings):
    """Database configuration (adapter-agnostic)."""

    model_config = SettingsConfigDict(
        env_prefix="SAAS_DB_",
        case_sensitive=False,
        extra="ignore",
    )

    db_adapter: str = "postgresql"  # Options: postgresql, mongodb, sqlserver
    db_url: str = "postgresql://localhost/saas_db"


class AuthSettings(BaseSettings):
    """Authentication and JWT configuration."""

    model_config = SettingsConfigDict(
        env_prefix="SAAS_AUTH_",
        case_sensitive=False,
        extra="ignore",
    )

    jwt_secret: str = "your-secret-key-change-in-production"
    jwt_algorithm: str = "HS256"
    jwt_expiration_hours: int = 24


class BillingSettings(BaseSettings):
    """Billing configuration."""

    model_config = SettingsConfigDict(
        env_prefix="SAAS_BILLING_",
        case_sensitive=False,
        extra="ignore",
    )

    trial_duration_days: int = 15
    trial_max_companies: int = 3
    trial_max_studio_users: int = 2
    trial_max_company_users: int = 2


class Settings(BaseSettings):
    """Root settings."""

    model_config = SettingsConfigDict(
        env_prefix="SAAS_",
        env_nested_delimiter="__",
        case_sensitive=False,
        extra="ignore",
    )

    environment: str = "development"
    debug: bool = True
    app_name: str = "SaaS Platform API"
    app_version: str = "0.1.0"
    log_level: str = "INFO"
    host: str = "0.0.0.0"
    port: int = 8000
    cors_origins: list[str] = Field(default_factory=lambda: ["*"])
    database: DatabaseSettings = Field(default_factory=DatabaseSettings)
    auth: AuthSettings = Field(default_factory=AuthSettings)
    billing: BillingSettings = Field(default_factory=BillingSettings)


settings = Settings()
