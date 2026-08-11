from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, File, UploadFile, status, Depends, HTTPException, Form

from app.api.v1.deps import get_ingestion_service
from app.core.config import get_settings
from app.schemas.document import (
    ChunkStrategy,
    DocumentUploadResponse,
)
from app.services.ingestion.service import IngestionService


router = APIRouter(prefix="/documents", tags=["Documents"])

ALLOWED_EXTENSIONS: frozenset[str] = frozenset({".pdf", ".txt"})

@router.post(
    "/upload",
    response_model=DocumentUploadResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_document(
    file: Annotated[UploadFile, File(...)],
    service: Annotated[IngestionService, Depends(get_ingestion_service)],
    strategy: Annotated[ChunkStrategy, Form()] = ChunkStrategy.FIXED,
) -> DocumentUploadResponse:
    if file.filename is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Filename is required.",
        )

    extension = Path(file.filename).suffix.lower()
    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=f"Unsupported file type '{extension}'. Allowed: .pdf, .txt",
        )

    content = await file.read()
    max_bytes = get_settings().max_upload_size_mb * 1024 * 1024
    if len(content) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=(
                f"File exceeds the {get_settings().max_upload_size_mb} MB upload limit."
            ),
        )

    return await service.ingest(file.filename, content, strategy)