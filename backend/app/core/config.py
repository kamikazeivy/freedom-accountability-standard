from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str
    redis_url: str

    s3_endpoint_url: str
    s3_access_key_id: str
    s3_secret_access_key: str
    s3_bucket: str
    s3_region: str = "auto"

    jwt_secret: str
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 1440

    anthropic_api_key: str = ""

    google_client_id: str = ""
    google_client_secret: str = ""

    # Model choices kept centralized so a version bump is a one-line change,
    # not a grep-and-replace across the pipeline.
    ocr_model: str = "claude-sonnet-5"
    vision_tagging_model: str = "claude-sonnet-5"
    librarian_model: str = "claude-sonnet-5"
    embedding_model: str = "voyage-3"


@lru_cache
def get_settings() -> Settings:
    return Settings()
