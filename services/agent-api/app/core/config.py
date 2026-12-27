from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration loaded from environment variables."""

    app_name: str = "TalentTrace Agent API"
    app_env: str = "development"
    agent_api_host: str = "127.0.0.1"
    agent_api_port: int = 8001
    core_api_base_url: str = "http://localhost:8000/api/v1"
    llm_provider: str = "openai"
    llm_api_key: str = ""
    llm_base_url: str = "https://api.openai.com/v1"
    llm_model: str = "gpt-4o-mini"
    llm_timeout_seconds: float = 12.0
    llm_max_retries: int = 2
    llm_prompt_cost_per_1k_usd: float = 0.00015
    llm_completion_cost_per_1k_usd: float = 0.00060
    prompt_version: str = "2026.12.v2"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()
