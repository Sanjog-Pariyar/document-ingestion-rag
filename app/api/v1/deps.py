from __future__ import annotations

from fastapi import Depends

from app.core.clients import get_mongo_db, get_openai, get_qdrant, get_redis
from app.core.config import Settings, get_settings
from app.services.chat.memory import ChatMemory
from app.services.chat.rag import ChatService
from app.services.chat.retriever import Retriever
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


def get_chat_service(settings: Settings = Depends(get_settings)) -> ChatService:
    return ChatService(
        openai=get_openai(),
        mongo=get_mongo_db(),
        memory=ChatMemory(
            redis=get_redis(),
            ttl_seconds=settings.chat_history_ttl_seconds,
            max_turns=settings.chat_history_max_turns,
        ),
        retriever=Retriever(
            openai=get_openai(),
            qdrant=get_qdrant(),
            collection=settings.qdrant_collection,
            top_k=settings.vector_search_top_k,
            embedding_model=settings.openai_embedding_model,
        ),
        model=settings.openai_chat_model,
    )
