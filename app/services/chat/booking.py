from __future__ import annotations

import json
from datetime import date, datetime

from openai import AsyncOpenAI
from openai.types.chat import ChatCompletionMessageParam

from app.schemas.chat import BookingCreate

_BOOK_INTERVIEW_TOOL: dict[str, object] = {
    "type": "function",
    "function": {
        "name": "book_interview",
        "description": (
            "Book an interview for the user. Extract the candidate's name, email, "
            "interview date and interview time from the conversation. Convert "
            "relative dates (e.g. 'tomorrow', 'next Monday') into concrete calendar "
            "dates using today's date."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Candidate's full name."},
                "email": {"type": "string", "description": "Candidate's email address."},
                "date": {
                    "type": "string",
                    "description": "Interview date in YYYY-MM-DD format.",
                },
                "time": {
                    "type": "string",
                    "description": "Interview time in 24-hour HH:MM format.",
                },
            },
            "required": ["name", "email", "date", "time"],
        },
    },
}


class BookingExtractionError(Exception):
    pass


async def try_extract_booking(
    client: AsyncOpenAI,
    model: str,
    message: str,
) -> BookingCreate | None:
    messages: list[ChatCompletionMessageParam] = [
        {
            "role": "system",
            "content": (
                f"Today is {date.today().isoformat()}. Always convert relative dates "
                "to concrete YYYY-MM-DD dates."
            ),
        },
        {"role": "user", "content": message},
    ]
    response = await client.chat.completions.create(
        model=model,
        messages=messages,
        tools=[_BOOK_INTERVIEW_TOOL],
        tool_choice="auto",
        temperature=0,
    )
    tool_calls = response.choices[0].message.tool_calls
    if not tool_calls:
        return None
    for tool_call in tool_calls:
        if tool_call.function.name == "book_interview":
            arguments = json.loads(tool_call.function.arguments)
            return BookingCreate(**arguments)
    return None


def validate_booking_schedule(booking: BookingCreate) -> None:
    scheduled_at = datetime.combine(booking.date, booking.time)
    if scheduled_at <= datetime.now():
        raise BookingExtractionError(
            "The requested interview time is in the past. "
            "Please provide a future date and time."
        )
