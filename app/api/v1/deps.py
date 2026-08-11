

from fastapi import Depends

from app.core.config import Settings, get_settings
from app.services.ingestion.service import IngestionService

def get_ingestion_service(
    settings: Settings = Depends(get_settings),
) -> IngestionService:
    return IngestionService(
        chunk_size=settings.chunk_size,
        chunk_overlap=settings.chunk_overlap,
    )