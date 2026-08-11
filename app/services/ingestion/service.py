from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from uuid import UUID, uuid4

from fastapi import HTTPException, status
from motor.motor_asyncio import AsyncIOMotorDatabase
from openai import AsyncOpenAI
from qdrant_client import AsyncQdrantClient
from qdrant_client.http.models import PointStruct

from app.schemas.document import ChunkStrategy, DocumentUploadResponse
from app.services.embeddings import embed_texts
from app.services.ingestion.chunker import get_chunker
from app.services.ingestion.parser import extract_text
from app.services.metadata_store import DOCUMENTS_COLLECTION
from app.services.vector_store import ensure_collection


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class IngestionService:
    def __init__(
        self,
        *,
        openai: AsyncOpenAI,
        qdrant: AsyncQdrantClient,
        mongo: AsyncIOMotorDatabase,
        collection: str,
        embedding_model: str,
        embedding_dim: int,
        embedding_batch_size: int,
        chunk_size: int,
        chunk_overlap: int,
    ) -> None:
        self._openai = openai
        self._qdrant = qdrant
        self._mongo = mongo
        self._collection = collection
        self._embedding_model = embedding_model
        self._embedding_dim = embedding_dim
        self._embedding_batch_size = embedding_batch_size
        self._chunk_size = chunk_size
        self._chunk_overlap = chunk_overlap

    async def ingest(
        self,
        filename: str,
        content: bytes,
        strategy: ChunkStrategy,
    ) -> DocumentUploadResponse:
        text = await extract_text(filename, content)
        if not text.strip():
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="No extractable text found in the file.",
            )

        chunker = get_chunker(strategy, self._chunk_size, self._chunk_overlap)
        chunks = chunker.chunk(text)
        document_id = uuid4()
        file_type = Path(filename).suffix.lower()
        now = _utcnow()

        await self._mongo[DOCUMENTS_COLLECTION].insert_one(
            {
                "document_id": str(document_id),
                "filename": filename,
                "file_type": file_type,
                "file_size": len(content),
                "chunk_count": len(chunks),
                "strategy": strategy.value,
                "status": "processing",
                "created_at": now,
                "indexed_at": None,
            }
        )

        await ensure_collection(self._qdrant, self._collection, self._embedding_dim)

        vectors = await embed_texts(
            self._openai,
            self._embedding_model,
            chunks,
            self._embedding_batch_size,
        )

        points = [
            PointStruct(
                id=uuid4(),
                vector=vector,
                payload={
                    "document_id": str(document_id),
                    "chunk_index": index,
                    "text": chunk,
                },
            )
            for index, (chunk, vector) in enumerate(zip(chunks, vectors))
        ]
        if points:
            await self._qdrant.upsert(
                collection_name=self._collection,
                points=points,
                wait=True,
            )

        indexed_at = _utcnow()
        await self._mongo[DOCUMENTS_COLLECTION].update_one(
            {"document_id": str(document_id)},
            {"$set": {"status": "indexed", "indexed_at": indexed_at}},
        )

        return DocumentUploadResponse(
            document_id=document_id,
            filename=filename,
            file_type=file_type,
            file_size=len(content),
            chunk_count=len(chunks),
            strategy=strategy,
            status="indexed",
        )

    async def get_document(self, document_id: UUID) -> dict | None:
        return await self._mongo[DOCUMENTS_COLLECTION].find_one(
            {"document_id": str(document_id)}
        )
