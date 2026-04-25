from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_ignore_empty=True,
        extra="ignore",
    )

    app_name: str = Field(default="BankOps Release Control Platform", alias="APP_NAME")
    app_env: str = Field(default="development", alias="APP_ENV")
    app_host: str = Field(default="0.0.0.0", alias="APP_HOST")
    app_port: int = Field(default=8000, alias="APP_PORT")
    database_url: str = Field(
        default="sqlite:///./generated/bankops-release-control.db",
        alias="DATABASE_URL",
    )
    auto_create_schema: bool = Field(default=True, alias="AUTO_CREATE_SCHEMA")
    enable_metrics: bool = Field(default=True, alias="ENABLE_METRICS")
    storage_root: Path = Field(default=Path("generated"), alias="STORAGE_ROOT")
    release_output_dir: Path = Field(
        default=Path("generated/releases"),
        alias="RELEASE_OUTPUT_DIR",
    )
    gitops_repo_url: str = Field(
        default="https://github.com/TryCalling/bankops-release-control-platform",
        alias="GITOPS_REPO_URL",
    )
    default_target_environments: str = Field(
        default="sit,uat,prod",
        alias="DEFAULT_TARGET_ENVIRONMENTS",
    )
    telegram_bot_token: str | None = Field(default=None, alias="TELEGRAM_BOT_TOKEN")
    telegram_chat_id: str | None = Field(default=None, alias="TELEGRAM_CHAT_ID")

    def ensure_storage_layout(self) -> None:
        self.storage_root.mkdir(parents=True, exist_ok=True)
        self.release_output_dir.mkdir(parents=True, exist_ok=True)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
