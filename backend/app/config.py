"""
AeroTwin AI — Application Configuration

Typed configuration management using Pydantic Settings v2. Loads
environment variables with validation, type coercion, and caching.
Supports development, testing, and production environments.

Design decisions:
- Single Settings class with all env vars (avoids scattered configs).
- Property accessors for derived values (cors_origins_list, etc.).
- lru_cache on get_settings() ensures one singleton across the app.
- Field aliases match UPPER_CASE env var convention.
- Validation via field_validator for type coercion.
"""

from functools import lru_cache
from typing import ClassVar, Self

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# Secrets shipped with the repository / dev compose. In production these
# must never be used — a deployment using them can forge tokens and
# decrypt "encrypted" fields. Failing fast at boot is safer than failing
# silently at runtime.
KNOWN_INSECURE_SECRETS = {
    "change-me-to-a-random-string",
    "change-me-to-a-random-secret-key",
    "change-me-to-a-jwt-secret",
    "aerotwin-local-dev-key-insecure",
    "aerotwin-local-jwt-key-insecure",
    "local-dev-key",
    "local-jwt-key",
}


class Settings(BaseSettings):
    """Application settings loaded from environment variables with validation.

    Usage::
        settings = get_settings()
        database_url = settings.database_url
    """

    model_config: ClassVar[SettingsConfigDict] = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ── Application Metadata ─────────────────────────────────────
    app_name: str = Field(default="AeroTwin AI", alias="APP_NAME")
    app_version: str = Field(default="0.1.0", alias="APP_VERSION")
    app_env: str = Field(default="development", alias="APP_ENV")
    debug: bool = Field(default=True, alias="DEBUG")
    secret_key: str = Field(default="change-me-to-a-random-secret-key", alias="SECRET_KEY")

    # ── Database ─────────────────────────────────────────────────
    database_url: str = Field(
        default="postgresql+asyncpg://aerotwin:aerotwin@localhost:5432/aerotwin",
        alias="DATABASE_URL",
    )
    database_sync_url: str = Field(
        default="postgresql://aerotwin:aerotwin@localhost:5432/aerotwin",
        alias="DATABASE_SYNC_URL",
    )
    database_pool_size: int = Field(default=20, alias="DATABASE_POOL_SIZE", ge=1, le=100)
    database_max_overflow: int = Field(default=10, alias="DATABASE_MAX_OVERFLOW", ge=0, le=50)
    database_pool_timeout: int = Field(default=30, alias="DATABASE_POOL_TIMEOUT", ge=1)
    database_pool_recycle: int = Field(default=3600, alias="DATABASE_POOL_RECYCLE", ge=60)
    database_echo: bool = Field(default=False, alias="DATABASE_ECHO")

    # ── Redis / Cache ────────────────────────────────────────────
    redis_url: str = Field(default="redis://localhost:6379/0", alias="REDIS_URL")

    # ── Google Cloud Platform ────────────────────────────────────
    google_cloud_project: str = Field(default="aerotwin-dev", alias="GOOGLE_CLOUD_PROJECT")
    google_cloud_location: str = Field(default="us-central1", alias="GOOGLE_CLOUD_LOCATION")
    google_application_credentials: str | None = Field(
        default=None, alias="GOOGLE_APPLICATION_CREDENTIALS"
    )

    # ── Cloud Storage Buckets ────────────────────────────────────
    gcs_raw_images_bucket: str = Field(
        default="aerotwin-raw-images-dev", alias="GCS_RAW_IMAGES_BUCKET"
    )
    gcs_processed_bucket: str = Field(
        default="aerotwin-processed-dev", alias="GCS_PROCESSED_BUCKET"
    )
    gcs_thumbnails_bucket: str = Field(
        default="aerotwin-thumbnails-dev", alias="GCS_THUMBNAILS_BUCKET"
    )
    gcs_reports_bucket: str = Field(
        default="aerotwin-reports-dev", alias="GCS_REPORTS_BUCKET"
    )
    gcs_temp_bucket: str = Field(default="aerotwin-temp-dev", alias="GCS_TEMP_BUCKET")
    gcs_artifacts_bucket: str = Field(
        default="aerotwin-artifacts-dev", alias="GCS_ARTIFACTS_BUCKET"
    )

    # ── JWT Authentication ───────────────────────────────────────
    jwt_secret_key: str = Field(default="change-me-to-a-jwt-secret", alias="JWT_SECRET_KEY")
    jwt_algorithm: str = Field(default="HS256", alias="JWT_ALGORITHM")
    jwt_issuer: str = Field(default="aerotwin-ai", alias="JWT_ISSUER")
    access_token_expire_minutes: int = Field(
        default=15, alias="ACCESS_TOKEN_EXPIRE_MINUTES", ge=1, le=1440
    )
    refresh_token_expire_days: int = Field(
        default=30, alias="REFRESH_TOKEN_EXPIRE_DAYS", ge=1, le=365
    )

    # ── OAuth 2.0 / Google Sign-In ──────────────────────────────
    google_oauth_client_id: str | None = Field(default=None, alias="GOOGLE_OAUTH_CLIENT_ID")
    google_oauth_client_secret: str | None = Field(default=None, alias="GOOGLE_OAUTH_CLIENT_SECRET")
    google_oauth_issuer: str = Field(
        default="https://accounts.google.com", alias="GOOGLE_OAUTH_ISSUER"
    )

    # ── Field encryption (Fernet, 44-char urlsafe base64 key) ────
    field_encryption_key: str | None = Field(default=None, alias="FIELD_ENCRYPTION_KEY")
    field_encryption_previous_keys: str = Field(
        default="", alias="FIELD_ENCRYPTION_PREVIOUS_KEYS",
        description="Comma-separated legacy Fernet keys tried for decryption during rotation",
    )

    # ── Firebase ─────────────────────────────────────────────────
    firebase_project_id: str = Field(default="aerotwin-dev", alias="FIREBASE_PROJECT_ID")
    firebase_private_key_id: str | None = Field(default=None, alias="FIREBASE_PRIVATE_KEY_ID")
    firebase_private_key: str | None = Field(default=None, alias="FIREBASE_PRIVATE_KEY")
    firebase_client_email: str | None = Field(default=None, alias="FIREBASE_CLIENT_EMAIL")
    firebase_client_id: str | None = Field(default=None, alias="FIREBASE_CLIENT_ID")

    # ── External APIs ────────────────────────────────────────────
    weather_api_key: str | None = Field(default=None, alias="WEATHER_API_KEY")
    gemini_api_key: str | None = Field(default=None, alias="GEMINI_API_KEY")

    # ── Logging ──────────────────────────────────────────────────
    log_level: str = Field(default="DEBUG", alias="LOG_LEVEL")
    log_format: str = Field(default="json", alias="LOG_FORMAT")
    sentry_dsn: str | None = Field(default=None, alias="SENTRY_DSN")

    # ── CORS ─────────────────────────────────────────────────────
    cors_origins: str = Field(
        default="http://localhost:3000,http://localhost:5173",
        alias="CORS_ORIGINS",
    )

    # ── Rate Limiting ────────────────────────────────────────────
    rate_limit_per_minute: int = Field(default=100, alias="RATE_LIMIT_PER_MINUTE", ge=1)
    rate_limit_per_hour: int = Field(default=1000, alias="RATE_LIMIT_PER_HOUR", ge=1)

    # ── Upload Limits ────────────────────────────────────────────
    max_upload_size_mb: int = Field(default=100, alias="MAX_UPLOAD_SIZE_MB", ge=1, le=500)
    max_batch_upload_size_mb: int = Field(default=500, alias="MAX_BATCH_UPLOAD_SIZE_MB", ge=1, le=2000)
    allowed_image_types: str = Field(
        default="image/jpeg,image/png,image/tiff",
        alias="ALLOWED_IMAGE_TYPES",
    )

    # ── Google ADK Agent Configuration ───────────────────────────
    agent_model: str = Field(default="gemini-flash-latest", alias="AGENT_MODEL")
    agent_temperature: float = Field(default=0.2, alias="AGENT_TEMPERATURE", ge=0.0, le=2.0)
    agent_max_tokens: int = Field(default=4096, alias="AGENT_MAX_TOKENS", ge=1, le=65536)
    agent_workflow_timeout_seconds: int = Field(
        default=600, alias="AGENT_WORKFLOW_TIMEOUT_SECONDS", ge=1, le=3600
    )

    # ── Notifications ────────────────────────────────────────────
    smtp_host: str | None = Field(default=None, alias="SMTP_HOST")
    smtp_port: int = Field(default=587, alias="SMTP_PORT", ge=1, le=65535)
    smtp_username: str | None = Field(default=None, alias="SMTP_USERNAME")
    smtp_password: str | None = Field(default=None, alias="SMTP_PASSWORD")
    fcm_server_key: str | None = Field(default=None, alias="FCM_SERVER_KEY")

    # ── Derived Properties ───────────────────────────────────────

    @property
    def cors_origins_list(self) -> list[str]:
        """Parse CORS origins from comma-separated string to list."""
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def allowed_image_types_list(self) -> list[str]:
        """Parse allowed image types from comma-separated string to list."""
        return [t.strip() for t in self.allowed_image_types.split(",") if t.strip()]

    @property
    def is_development(self) -> bool:
        """Check if running in development environment."""
        return self.app_env == "development"

    @property
    def is_testing(self) -> bool:
        """Check if running in testing environment."""
        return self.app_env == "testing"

    @property
    def is_production(self) -> bool:
        """Check if running in production environment."""
        return self.app_env == "production"

    # ── Validators ───────────────────────────────────────────────

    @field_validator("debug", mode="before")
    @classmethod
    def validate_debug(cls, value: str | bool) -> bool:
        """Coerce string debug values to boolean."""
        if isinstance(value, bool):
            return value
        return value.lower() in ("true", "1", "yes", "on")

    @field_validator("app_env", mode="before")
    @classmethod
    def validate_app_env(cls, value: str) -> str:
        """Ensure app_env is one of the allowed values."""
        allowed = {"development", "testing", "staging", "production"}
        if value.lower() not in allowed:
            raise ValueError(f"APP_ENV must be one of {allowed}, got '{value}'")
        return value.lower()

    @field_validator("log_level", mode="before")
    @classmethod
    def validate_log_level(cls, value: str) -> str:
        """Ensure log level is valid."""
        allowed = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
        upper = value.upper()
        if upper not in allowed:
            raise ValueError(f"LOG_LEVEL must be one of {allowed}, got '{value}'")
        return upper

    @model_validator(mode="after")
    def fail_fast_on_insecure_production_secrets(self) -> Self:
        """Refuse to boot in production with known-default signing keys."""
        if self.app_env == "production":
            if self.jwt_secret_key in KNOWN_INSECURE_SECRETS:
                raise ValueError(
                    "JWT_SECRET_KEY is a known development default; set a strong "
                    "random value before running in production."
                )
            if self.secret_key in KNOWN_INSECURE_SECRETS:
                raise ValueError(
                    "SECRET_KEY is a known development default; set a strong "
                    "random value before running in production."
                )
        return self


@lru_cache
def get_settings() -> Settings:
    """Return cached settings singleton.

    Use this function everywhere instead of instantiating Settings directly
    to ensure consistent configuration across the application.
    """
    return Settings()
