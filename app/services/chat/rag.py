from __future__ import annotations

from datetime import date, datetime, time, timezone
from uuid import uuid4

from motor.motor_asyncio import AsyncIOMotorDatabase
from openai import AsyncOpenAI
from pydantic import ValidationError

from app.schemas.chat import BookingCreate, BookingResponse, ChatResponse
from app.services.chat.booking import (
    BookingExtractionError,
    try_extract_booking,
    validate_booking_schedule,
)
from app.services.chat.memory import ChatMemory
from app.services.chat.retriever import Retriever
from app.services.metadata_store import BOOKINGS_COLLECTION


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class ChatService:
    def __init__(
        self,
        *,
        openai: AsyncOpenAI,
        mongo: AsyncIOMotorDatabase,
        memory: ChatMemory,
        retriever: Retriever,
        model: str,
    ) -> None:
        self._openai = openai
        self._mongo = mongo
        self._memory = memory
        self._retriever = retriever
        self._model = model

    async def chat(self, session_id: str, message: str) -> ChatResponse:
        await self._memory.add(session_id, "user", message)
        history = await self._memory.history(session_id)

        context = await self._retriever.retrieve(message)

        booking: BookingResponse | None = None
        booking_error: str | None = None
        try:
            extracted = await try_extract_booking(self._openai, self._model, message)
            if extracted is not None:
                validate_booking_schedule(extracted)
                booking = await self._persist_booking(extracted)
        except (ValidationError, BookingExtractionError, ValueError, TypeError) as exc:
            booking_error = str(exc)

        system_prompt = self._build_system_prompt(context, booking, booking_error)
        messages: list[dict[str, str]] = [
            {"role": "system", "content": system_prompt},
            *history,
        ]
        response = await self._openai.chat.completions.create(
            model=self._model,
            messages=messages,
            temperature=0.2,
        )
        answer = response.choices[0].message.content or ""
        await self._memory.add(session_id, "assistant", answer)
        return ChatResponse(session_id=session_id, answer=answer, booking=booking)

    async def _persist_booking(self, booking: BookingCreate) -> BookingResponse:
        booking_id = str(uuid4())
        now = _utcnow()
        await self._mongo[BOOKINGS_COLLECTION].insert_one(
            {
                "booking_id": booking_id,
                "name": booking.name,
                "email": booking.email,
                "date": booking.date.isoformat(),
                "time": booking.time.isoformat(),
                "created_at": now,
            }
        )
        return BookingResponse(
            booking_id=booking_id,
            name=booking.name,
            email=booking.email,
            date=booking.date,
            time=booking.time,
            created_at=now,
        )

    async def list_bookings(self) -> list[BookingResponse]:
        cursor = self._mongo[BOOKINGS_COLLECTION].find().sort("created_at", -1).limit(100)
        bookings: list[BookingResponse] = []
        async for document in cursor:
            bookings.append(
                BookingResponse(
                    booking_id=document["booking_id"],
                    name=document["name"],
                    email=document["email"],
                    date=date.fromisoformat(document["date"]),
                    time=time.fromisoformat(document["time"]),
                    created_at=document["created_at"],
                )
            )
        return bookings

    @staticmethod
    def _build_system_prompt(
        context: list[str],
        booking: BookingResponse | None,
        booking_error: str | None,
    ) -> str:
        parts = [
            "You are a helpful assistant that answers questions strictly using the "
            "provided document excerpts and the conversation history.",
        ]
        if context:
            excerpts = "\n\n".join(f"- {excerpt}" for excerpt in context)
            parts.append(f"Relevant document excerpts:\n{excerpts}")
        else:
            parts.append(
                "No relevant document excerpts were found; say so if you cannot answer."
            )
        if booking is not None:
            parts.append(
                f"The user's interview booking was confirmed (id {booking.booking_id}): "
                f"{booking.name} <{booking.email}> on {booking.date.isoformat()} at "
                f"{booking.time.isoformat()}. Confirm the booking details to the user."
            )
        if booking_error is not None:
            parts.append(
                f"The user tried to book an interview but the request was invalid: "
                f"{booking_error}. Politely ask for the missing or corrected details."
            )
        parts.append(
            "Answer concisely. If the information is not in the excerpts, say you "
            "don't know."
        )
        return "\n\n".join(parts)
