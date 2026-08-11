from datetime import datetime
from enum import Enum
from uuid import UUID

from pydantic import BaseModel

class ChunkStrategy(str, Enum):
    FIXED = "fixed"
    SENTENCE = "sentence"


class DocumentUploadResponse(BaseModel):
    document_id: UUID
    filename: str
    file_type: str
    file_size: int
    chunk_count: int
    strategy: ChunkStrategy
    status: str


class DocumentResponse(DocumentUploadResponse):
    created_at: datetime
    indexed_at: datetime | None = None
