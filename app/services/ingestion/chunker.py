from __future__ import annotations

import re
from abc import ABC, abstractmethod

from app.schemas.document import ChunkStrategy

_SENTENCE_BOUNDARY_RE = re.compile(r"(?<=[.!?])\s+|\n+")


class Chunker(ABC):
    @abstractmethod
    def chunk(self, text: str) -> list[str]:
        """Split text into a list of chunks."""


class FixedSizeChunker(Chunker):
    def __init__(self, size: int, overlap: int) -> None:
        if size <= 0:
            raise ValueError("Chunk size must be positive.")
        if overlap < 0 or overlap >= size:
            raise ValueError("Overlap must be >= 0 and < size.")
        self._size = size
        self._step = size - overlap

    def chunk(self, text: str) -> list[str]:
        text = text.strip()
        if not text:
            return []
        if len(text) <= self._size:
            return [text]
        chunks: list[str] = []
        start = 0
        while start < len(text):
            chunk = text[start : start + self._size].strip()
            if chunk:
                chunks.append(chunk)
            if start + self._size >= len(text):
                break
            start += self._step
        return chunks


class SentenceChunker(Chunker):
    def __init__(self, max_chunk_size: int) -> None:
        if max_chunk_size <= 0:
            raise ValueError("max_chunk_size must be positive.")
        self._max_chunk_size = max_chunk_size

    def chunk(self, text: str) -> list[str]:
        text = text.strip()
        if not text:
            return []
        sentences = [s.strip() for s in _SENTENCE_BOUNDARY_RE.split(text) if s.strip()]
        if not sentences:
            return []
        chunks: list[str] = []
        current = ""
        for sentence in sentences:
            if current and len(current) + 1 + len(sentence) > self._max_chunk_size:
                chunks.append(current)
                current = sentence
            else:
                current = f"{current} {sentence}".strip()
        if current:
            chunks.append(current)
        if any(len(chunk) > self._max_chunk_size for chunk in chunks):
            fallback = FixedSizeChunker(self._max_chunk_size, 0)
            return [piece for chunk in chunks for piece in fallback.chunk(chunk)]
        return chunks


def get_chunker(strategy: ChunkStrategy, chunk_size: int, chunk_overlap: int) -> Chunker:
    if strategy is ChunkStrategy.FIXED:
        return FixedSizeChunker(chunk_size, chunk_overlap)
    if strategy is ChunkStrategy.SENTENCE:
        return SentenceChunker(chunk_size)
    raise ValueError(f"Unknown chunking strategy: {strategy!r}")
