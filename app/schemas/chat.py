from datetime import date, datetime, time

from pydantic import BaseModel, EmailStr, Field, field_validator


class ChatRequest(BaseModel):
    session_id: str = Field(min_length=1, max_length=128)
    message: str = Field(min_length=1, max_length=4096)


class BookingCreate(BaseModel):
    name: str = Field(min_length=1, max_length=256)
    email: EmailStr
    date: date
    time: time

    @field_validator("date")
    @classmethod
    def date_must_not_be_in_past(cls, value: date) -> date:
        if value < date.today():
            raise ValueError("Interview date cannot be in the past.")
        return value


class BookingResponse(BaseModel):
    booking_id: str
    name: str
    email: EmailStr
    date: date
    time: time
    created_at: datetime


class ChatResponse(BaseModel):
    session_id: str
    answer: str
    booking: BookingResponse | None = None
