from __future__ import annotations

import json

from redis.asyncio import Redis

ChatMessage = dict[str, str]


class ChatMemory:
    def __init__(self, redis: Redis, ttl_seconds: int, max_turns: int) -> None:
        self._redis = redis
        self._ttl_seconds = ttl_seconds
        self._max_messages = max_turns * 2

    @staticmethod
    def _key(session_id: str) -> str:
        return f"chat:{session_id}"

    async def history(self, session_id: str) -> list[ChatMessage]:
        raw = await self._redis.get(self._key(session_id))
        if raw is None:
            return []
        return json.loads(raw)

    async def add(self, session_id: str, role: str, content: str) -> None:
        messages = await self.history(session_id)
        messages.append({"role": role, "content": content})
        if len(messages) > self._max_messages:
            messages = messages[-self._max_messages :]
        await self._redis.set(
            self._key(session_id),
            json.dumps(messages),
            ex=self._ttl_seconds,
        )

    async def clear(self, session_id: str) -> None:
        await self._redis.delete(self._key(session_id))
