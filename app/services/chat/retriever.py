from __future__ import annotations

from openai import AsyncOpenAI
from qdrant_client import AsyncQdrantClient

from app.services.embeddings import embed_texts


class Retriever:
    def __init__(
        self,
        *,
        openai: AsyncOpenAI,
        qdrant: AsyncQdrantClient,
        collection: str,
        top_k: int,
        embedding_model: str,
    ) -> None:
        self._openai = openai
        self._qdrant = qdrant
        self._collection = collection
        self._top_k = top_k
        self._embedding_model = embedding_model

    async def retrieve(self, query: str, top_k: int | None = None) -> list[str]:
        [vector] = await embed_texts(self._openai, self._embedding_model, [query])
        hits = await self._qdrant.search(
            collection_name=self._collection,
            query_vector=vector,
            limit=top_k or self._top_k,
        )
        return [
            hit.payload["text"]
            for hit in hits
            if hit.payload and hit.payload.get("text")
        ]
