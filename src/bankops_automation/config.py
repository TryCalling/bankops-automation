from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    input_dir: Path = Path("examples/input")
    output_dir: Path = Path("examples/output")
    archive_dir: Path = Path("examples/archive")
    reject_dir: Path = Path("examples/reject")
    state_db_path: Path = Path("bankops-state.sqlite3")
    telegram_bot_token: str | None = None
    telegram_chat_id: str | None = None
    log_level: str = "INFO"
    http_timeout: float = 10.0
    max_retry_attempts: int = 3
    retry_wait_seconds: float = 2.0

    model_config = SettingsConfigDict(
        env_prefix="BANKOPS_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @field_validator("log_level")
    @classmethod
    def normalize_log_level(cls, value: str) -> str:
        return value.upper()

    def ensure_directories(self) -> None:
        for path in (self.input_dir, self.output_dir, self.archive_dir, self.reject_dir):
            path.mkdir(parents=True, exist_ok=True)

    @property
    def telegram_enabled(self) -> bool:
        return bool(self.telegram_bot_token and self.telegram_chat_id)

