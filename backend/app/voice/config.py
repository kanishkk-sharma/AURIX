from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

from ..config import ENV_FILE


class VoiceSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ENV_FILE, env_prefix="VOICE_", extra="ignore")

    server: str = "http://127.0.0.1:8000"
    gender: Literal["female", "male"] = "female"
    rate: int = 0  # percent, -50 to 100
    volume: int = 0  # percent, -50 to 50
    whisper_model: str = "small"
    language: Literal["auto", "en", "hi"] = "auto"
    silence_ms: int = 900
