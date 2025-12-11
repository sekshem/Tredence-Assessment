"""
Configuration management using Pydantic Settings.
"""

from typing import Literal

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Storage
    graph_store: Literal["memory", "sqlite"] = "memory"
    sqlite_url: str = "./data.db"

    # Execution limits
    max_loop: int = 5
    run_ttl_hours: int = 24
    max_code_size: int = 204800  # 200KB

    # Security
    api_key: str | None = None
    disable_auth: bool = False

    # Logging
    log_level: str = "INFO"

    # Server
    host: str = "0.0.0.0"
    port: int = 8000
    debug: bool = False

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


# Global settings instance
settings = Settings()

