"""
Application configuration loaded from environment variables.
Uses pydantic-settings for validation and type coercion.
"""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """All configuration is loaded from environment variables or .env file."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # ── Application ──────────────────────────────────────
    app_name: str = "HUEY"
    app_env: str = "development"
    debug: bool = True
    api_v1_prefix: str = "/api/v1"
    allowed_origins: str = "http://localhost:3000,http://localhost:8081"

    # ── PostgreSQL ───────────────────────────────────────
    database_url: str = "postgresql+asyncpg://huey:huey_dev_password@postgres:5432/huey_db"

    # ── Redis ────────────────────────────────────────────
    redis_url: str = "redis://:huey_redis_dev@redis:6379/0"

    # ── MinIO ────────────────────────────────────────────
    minio_endpoint: str = "minio:9000"
    minio_root_user: str = "huey_minio_dev"
    minio_root_password: str = "huey_minio_dev_secret"
    minio_use_ssl: bool = False
    minio_bucket_documents: str = "department-docs"
    minio_bucket_evidence: str = "service-evidence"
    minio_bucket_signatures: str = "signatures"

    # ── JWT ───────────────────────────────────────────────
    jwt_algorithm: str = "RS256"
    jwt_access_token_expire_minutes: int = 15
    jwt_refresh_token_expire_days: int = 7
    jwt_private_key: str | None = None  # PEM-encoded RSA private key
    jwt_public_key: str | None = None   # PEM-encoded RSA public key

    # ── Sentry ───────────────────────────────────────────
    sentry_dsn: str | None = None

    @property
    def origins_list(self) -> list[str]:
        """Parse comma-separated ALLOWED_ORIGINS into a list."""
        return [origin.strip() for origin in self.allowed_origins.split(",")]

    @property
    def is_development(self) -> bool:
        return self.app_env == "development"


# Singleton — import this everywhere
settings = Settings()
