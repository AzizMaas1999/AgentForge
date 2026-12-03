from functools import lru_cache

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    llm_api_key: SecretStr
    llm_base_url: str = "https://integrate.api.nvidia.com/v1"
    llm_model: str = "nvidia/nemotron-3.5-lightning-30b-a3b"

    llm_temperature: float = Field(default=0.6, ge=0, le=2)
    llm_max_tokens: int = Field(default=16384, gt=0)
    llm_timeout: int = Field(default=180, gt=0)
    llm_max_retries: int = Field(default=2, ge=0)
    llm_reasoning_budget: int = Field(default=4096, ge=0)


@lru_cache
def get_settings() -> Settings:
    return Settings()
