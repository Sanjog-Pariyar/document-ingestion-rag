from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from uuid import UUID, uuid4

from fastapi import HTTPException, status

from app.schemas.document import ChunkStrategy, DocumentUploadResponse
from app.services.ingestion.chunker import get_chunker
from app.services.ingestion.parser import extract_text


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class IngestionService:
    def __init__(
        self,
        *,
        chunk_size: int,
        chunk_overlap: int,
    ) -> None:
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
