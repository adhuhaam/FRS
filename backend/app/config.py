from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration for the Railway API service."""

    model_config = SettingsConfigDict(env_file=".env", env_prefix="FRS_")

    app_name: str = "FRS Recognition API"
    database_url: str = "sqlite:///./frs.db"
    embedding_provider: Literal["deterministic", "deepface"] = "deterministic"
    embedding_model: str = "ArcFace"
    embedding_dimension: int = 512
    cors_origins: str = "*"


@lru_cache
def get_settings() -> Settings:
    return Settings()
