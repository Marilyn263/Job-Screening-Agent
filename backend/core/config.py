"""
Central configuration for the Career Agent backend.

Loads secrets from `.env` (via pydantic-settings) and non-secret defaults
from `config/settings.yaml`. Import `settings` anywhere you need config.
"""
from functools import lru_cache
from pathlib import Path

import yaml
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent.parent  # career-agent/
CONFIG_DIR = BASE_DIR / "config"


class Settings(BaseSettings):
    # OpenAI
    openai_api_key: str = ""
    openai_model: str = "gpt-4.1"

    # Security / local single-user auth
    secret_key: str = "change-me"
    local_username: str = "me"
    local_password: str = "change-me"
    access_token_expire_minutes: int = 60 * 24 * 7  # 1 week, single-user convenience

    # Database
    database_url: str = f"sqlite:///{BASE_DIR / 'database' / 'career_agent.db'}"

    # Notifications
    notify_method: str = "webpage"  # "webpage" | "email"
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_password: str = ""
    notify_email_to: str = ""

    # Scheduler
    daily_run_time: str = "08:00"

    # Automation safety
    require_manual_submit_confirmation: bool = True

    model_config = SettingsConfigDict(
        env_file=str(CONFIG_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()


@lru_cache
def get_yaml_config() -> dict:
    yaml_path = CONFIG_DIR / "settings.yaml"
    if not yaml_path.exists():
        return {}
    with open(yaml_path, "r") as f:
        return yaml.safe_load(f) or {}


settings = get_settings()
yaml_config = get_yaml_config()
