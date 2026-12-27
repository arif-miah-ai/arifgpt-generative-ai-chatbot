from pydantic import BaseModel, Field, field_validator
from typing import Literal

class SessionCreate(BaseModel):
    title: str = Field(default="New conversation", min_length=1, max_length=100)

    @field_validator("title")
    @classmethod
    def strip_title(cls, value):
        value = value.strip()
        if not value: raise ValueError("Title cannot be empty")
        return value

class SessionView(BaseModel):
    id: str
    title: str
    created_at: str
    updated_at: str

class MessageView(BaseModel):
    role: Literal["user", "assistant"]
    content: str
    created_at: str
    model: str | None = None

class ChatRequest(BaseModel):
    session_id: str = Field(min_length=1, max_length=64)
    message: str = Field(min_length=1, max_length=4000)
    temperature: float | None = Field(default=None, ge=0, le=1)
    max_tokens: int | None = Field(default=None, ge=128, le=4096)

    @field_validator("message")
    @classmethod
    def strip_message(cls, value):
        value = value.strip()
        if not value: raise ValueError("Message cannot be empty")
        return value

class ChatResponse(BaseModel):
    session_id: str
    answer: str
    model: str
    latency_s: float
    ttft_s: float | None = None
    finish_reason: str | None = None
    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    total_tokens: int | None = None
