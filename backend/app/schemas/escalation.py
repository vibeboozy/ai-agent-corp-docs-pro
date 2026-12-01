# ANCHOR: schemas.escalation
# PURPOSE: Pydantic schemas for escalation API
# Dependencies: pydantic, uuid, datetime
# CRITICAL: Track expert answer for KB update
# DO: Support full escalation lifecycle

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class EscalationCreate(BaseModel):
    user_question: str = Field(..., min_length=1, max_length=10000)
    conversation_id: UUID | None = None
    notes: str | None = None


class EscalationResponse(BaseModel):
    id: UUID
    conversation_id: UUID | None
    user_question: str
    status: str
    expert_answer: str | None
    expert_name: str | None
    created_at: datetime
    answered_at: datetime | None
    closed_at: datetime | None
    notes: str | None

    model_config = {"from_attributes": True}


class EscalationAnswerRequest(BaseModel):
    expert_answer: str = Field(..., min_length=1, max_length=50000)
    expert_name: str | None = Field(None, max_length=255)


class EscalationListResponse(BaseModel):
    escalations: list[EscalationResponse]
    total: int
    offset: int
    limit: int