from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.v1.chat import router as chat_router
from app.api.v1.documents import router as documents_router
from app.core.clients import close_clients, init_clients


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_clients()
    yield
    await close_clients()


app = FastAPI(
    title="Document Ingestion & Conversational RAG API",
    version="0.1.0",
    lifespan=lifespan,
)

app.include_router(documents_router, prefix="/api/v1")
app.include_router(chat_router, prefix="/api/v1")


@app.get("/health")
async def health_check() -> dict[str, str]:
    return {"status": "ok"}
