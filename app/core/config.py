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
    
    
    qdrant_url: str = "http://localhost"
    qdrant_port: int = 6333
    qdrant_api_key: str | None = None
    qdrant_collection: str = "documents"
    embedding_dim: int = 1536
    
    openai_api_key: str = ""
    openai_embedding_model: str = "text-embedding-3-small"
    openai_chat_model: str = "gpt-4o-mini"
    
    mongodb_url: str = "mongodb://localhost:27017"
    mongodb_db: str = "document_ingestion"
    
    redis_url: str = "redis://localhost:6379/0"
    chat_history_ttl_seconds: int = 86_400
    chat_history_max_turns: int = 10


@lru_cache
def get_settings() -> Settings:
    return Settings()
