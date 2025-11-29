from __future__ import annotations

import os
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    TELEGRAM_BOT_TOKEN: str
    # Default to local SQLite for dev/test; override in .env for Postgres
    DATABASE_URL: str = "sqlite:///./data/tarazban.db"
    TZ: str = "Asia/Tehran"

    AI_PROVIDER: str = "none"  # none|openai|openrouter|assemblyai
    OPENAI_API_KEY: str | None = None
    PROVIDER_URL: str | None = None  # for OpenRouter style endpoints
    OPENROUTER_MODEL: str = "openrouter/auto"
    ASSEMBLYAI_API_KEY: str | None = None
    ASSEMBLYAI_USE_LEMUR: bool = False

    model_config = SettingsConfigDict(env_file='.env', env_ignore_empty=True)
    
    class Config:
        extra = "allow"  # This will allow extra fields


settings = Settings()  # type: ignore
