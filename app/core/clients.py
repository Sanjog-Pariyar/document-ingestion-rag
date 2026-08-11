from __future__ import annotations

import redis.asyncio as aioredis
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from openai import AsyncOpenAI
from qdrant_client import AsyncQdrantClient

from app.core.config import get_settings

_openai: AsyncOpenAI | None = None
_qdrant: AsyncQdrantClient | None = None
_redis: aioredis.Redis | None = None
_mongo_client: AsyncIOMotorClient | None = None
_mongo_db: AsyncIOMotorDatabase | None = None


async def init_clients() -> None:
    global _openai, _qdrant, _redis, _mongo_client, _mongo_db
    settings = get_settings()
    _openai = AsyncOpenAI(api_key=settings.openai_api_key)
    _qdrant = AsyncQdrantClient(
        url=settings.qdrant_url,
        port=settings.qdrant_port,
        api_key=settings.qdrant_api_key,
    )
    _redis = aioredis.from_url(settings.redis_url, decode_responses=True)
    _mongo_client = AsyncIOMotorClient(settings.mongodb_url)
    _mongo_db = _mongo_client[settings.mongodb_db]


async def close_clients() -> None:
    global _openai, _qdrant, _redis, _mongo_client, _mongo_db
    if _openai is not None:
        await _openai.close()
    if _qdrant is not None:
        await _qdrant.close()
    if _redis is not None:
        await _redis.aclose()
    if _mongo_client is not None:
        _mongo_client.close()
    _openai = None
    _qdrant = None
    _redis = None
    _mongo_client = None
    _mongo_db = None


def get_openai() -> AsyncOpenAI:
    if _openai is None:
        raise RuntimeError("Clients not initialised. Call init_clients() first.")
    return _openai


def get_qdrant() -> AsyncQdrantClient:
    if _qdrant is None:
        raise RuntimeError("Clients not initialised. Call init_clients() first.")
    return _qdrant


def get_redis() -> aioredis.Redis:
    if _redis is None:
        raise RuntimeError("Clients not initialised. Call init_clients() first.")
    return _redis


def get_mongo_db() -> AsyncIOMotorDatabase:
    if _mongo_db is None:
        raise RuntimeError("Clients not initialised. Call init_clients() first.")
    return _mongo_db
