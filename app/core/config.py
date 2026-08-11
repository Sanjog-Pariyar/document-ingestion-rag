from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )
    
    chunk_size: int = 500
    chunk_overlap: int = 50
    vector_search_top_k: int = 5
    embedding_batch_size: int = 64
    max_upload_size_mb: int = 10


@lru_cache
def get_settings() -> Settings:
    return Settings()
