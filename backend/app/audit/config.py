from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class AuditSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="AEROTWIN_AUDIT_",
        env_file=".env",
        extra="ignore",
    )

    max_entries: int = Field(default=10000, ge=100, le=100000)
    enable_persistence: bool = Field(default=True)
    export_format: str = Field(default="json")


@lru_cache
def get_audit_settings() -> AuditSettings:
    return AuditSettings()
