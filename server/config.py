"""Service configuration."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DATA_DIR = Path.home() / "Library" / "Application Support" / "PIR"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="PIR_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    vault_path: Path = Field(default=REPO_ROOT / "vault")
    db_path: Path = Field(default=DEFAULT_DATA_DIR / "pir.sqlite3")
    host: str = "127.0.0.1"
    port: int = 8765
    watcher_enabled: bool = True
    reconcile_interval_seconds: int = 300
    auto_capture_inbox: bool = True
    auto_capture_min_age_seconds: int = 60
    log_level: str = "INFO"
    api_token: str | None = None
    search_provider: str = "bing"
    proxy_enabled: bool = False
    proxy_openai_base_url: str = "https://api.openai.com"
    proxy_timeout_seconds: float = Field(default=300.0, gt=0)
    evidence_auto_verify: bool = False

    def ensure_directories(self) -> None:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        try:
            self.db_path.parent.chmod(0o700)
        except OSError:
            pass


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
