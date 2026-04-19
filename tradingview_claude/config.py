"""Application configuration loaded from environment / .env file."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    anthropic_api_key: str = ""
    claude_model: str = "claude-sonnet-4-6"

    # Optional: protect the /webhook endpoint with a bearer token
    webhook_secret: str = ""

    # Server
    host: str = "0.0.0.0"
    port: int = 8000


settings = Settings()
