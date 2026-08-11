from __future__ import annotations

from collections.abc import Iterable

from openai import AsyncOpenAI


async def embed_texts(
    client: AsyncOpenAI,
    model: str,
    texts: Iterable[str],
    batch_size: int = 64,
) -> list[list[float]]:
    items = list(texts)
    vectors: list[list[float]] = []
    for start in range(0, len(items), batch_size):
        batch = items[start : start + batch_size]
        response = await client.embeddings.create(model=model, input=batch)
        vectors.extend([entry.embedding for entry in response.data])
    return vectors
