from fastapi import FastAPI

from app.api.v1.documents import router as documents_router

app = FastAPI(
    title="Document Ingestion & Conversational RAG API"
)


app.include_router(documents_router, prefix="/api/v1")


@app.get("/health")
async def health_check() -> dict[str, str]:
    return {"status": "ok"}