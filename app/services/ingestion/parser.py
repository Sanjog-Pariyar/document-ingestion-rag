from __future__ import annotations

import io
from pathlib import Path

import pdfplumber
from fastapi import HTTPException, status
from starlette.concurrency import run_in_threadpool

ALLOWED_EXTENSIONS: frozenset[str] = frozenset({".pdf", ".txt"})


async def extract_text(filename: str, content: bytes) -> str:
    extension = Path(filename).suffix.lower()
    if extension == ".pdf":
        return await _extract_pdf(content)
    if extension == ".txt":
        return _extract_txt(content)
    raise HTTPException(
        status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
        detail=f"Unsupported file type '{extension}'. Allowed: .pdf, .txt",
    )


async def _extract_pdf(content: bytes) -> str:
    def _parse() -> str:
        pages: list[str] = []
        with pdfplumber.open(io.BytesIO(content)) as pdf:
            for page in pdf.pages:
                text = page.extract_text()
                if text:
                    pages.append(text)
        return "\n".join(pages)

    return await run_in_threadpool(_parse)


def _extract_txt(content: bytes) -> str:
    try:
        return content.decode("utf-8")
    except UnicodeDecodeError:
        return content.decode("latin-1")
