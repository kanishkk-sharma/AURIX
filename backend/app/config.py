from functools import lru_cache
from pathlib import Path

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

ENV_FILE = Path(__file__).resolve().parents[1] / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ENV_FILE, extra="ignore")

    openai_api_key: SecretStr = SecretStr("")
    openai_model: str = ""
    openai_base_url: str = "https://api.openai.com/v1"
    request_timeout: float = Field(60, gt=0)
    max_retries: int = Field(2, ge=0, le=5)
    history_messages: int = Field(20, ge=0, le=100)
    log_level: str = "INFO"
    automation_enabled: bool = True
    tool_reasoning_effort: str = "none"


@lru_cache
def get_settings() -> Settings:
    return Settings()
