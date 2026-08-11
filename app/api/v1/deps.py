from __future__ import annotations

from fastapi import Depends

from app.core.clients import get_mongo_db, get_openai, get_qdrant
from app.core.config import Settings, get_settings
from app.services.ingestion.service import IngestionService


def get_ingestion_service(
    settings: Settings = Depends(get_settings),
) -> IngestionService:
    return IngestionService(
        openai=get_openai(),
        qdrant=get_qdrant(),
        mongo=get_mongo_db(),
        collection=settings.qdrant_collection,
        embedding_model=settings.openai_embedding_model,
        embedding_dim=settings.embedding_dim,
        embedding_batch_size=settings.embedding_batch_size,
        chunk_size=settings.chunk_size,
        chunk_overlap=settings.chunk_overlap,
    )