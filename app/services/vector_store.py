from __future__ import annotations

from qdrant_client import AsyncQdrantClient
from qdrant_client.http.models import Distance, VectorParams


async def ensure_collection(
    client: AsyncQdrantClient,
    collection_name: str,
    vector_size: int,
) -> None:
    collections = await client.get_collections()
    existing = {collection.name for collection in collections.collections}
    if collection_name in existing:
        return
    await client.create_collection(
        collection_name=collection_name,
        vectors_config=VectorParams(size=vector_size, distance=Distance.COSINE),
    )
