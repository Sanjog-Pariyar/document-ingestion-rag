from datetime import datetime
from enum import Enum
from uuid import UUID

from pydantic import BaseModel



class DocumentUploadResponse(BaseModel):
    document_id: UUID
    filename: str
    file_type: str
    file_size: int
    status: str


class DocumentResponse(DocumentUploadResponse):
    created_at: datetime
    indexed_at: datetime | None = None
