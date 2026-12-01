# ANCHOR: schemas.message
# PURPOSE: Pydantic schemas for message API
# Dependencies: pydantic, uuid
# CRITICAL: Follow answer template format
# DO: Validate message length, content

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field


class MessageCreate(BaseModel):
    content: str = Field(..., min_length=1, max_length=10000)
    conversation_id: UUID | None = None


class MessageResponse(BaseModel):
    id: UUID
    conversation_id: UUID
    role: Literal["user", "assistant", "expert"]
    content: str
    citations: str | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class MessageWithContext(BaseModel):
    id: UUID
    conversation_id: UUID
    role: Literal["user", "assistant", "expert"]
    content: str
    citations: str | None = None
    created_at: datetime
    thinking: str | None = None

    model_config = {"from_attributes": True}


class ConversationCreate(BaseModel):
    title: str | None = Field(None, max_length=255)


class ConversationResponse(BaseModel):
    id: UUID
    title: str | None
    created_at: datetime
    updated_at: datetime
    last_message: str | None = None

    model_config = {"from_attributes": True}


class ConversationListResponse(BaseModel):
    conversations: list[ConversationResponse]
    total: int
    offset: int
    limit: int