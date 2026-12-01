# ANCHOR: api.v1.endpoints.conversations
# PURPOSE: Conversation management endpoints
# Dependencies: Conversation model, database
# CRITICAL: Return conversations with last message preview
# DO: Support pagination
# DONT: Return PII in conversation list

import uuid
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.conversation import Conversation, Message
from app.schemas import ConversationCreate, ConversationListResponse, ConversationResponse
from app.utils.exceptions import NotFoundError
from app.utils.logging import get_logger

logger = get_logger(__name__)
router = APIRouter()


@router.get("", response_model=ConversationListResponse)
async def list_conversations(
    db: AsyncSession = Depends(get_db),
    offset: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
) -> ConversationListResponse:
    stmt = select(Conversation).order_by(Conversation.updated_at.desc())
    count_stmt = select(Conversation)

    result = await db.execute(stmt.offset(offset).limit(limit))
    count_result = await db.execute(count_stmt)

    conversations = result.scalars().all()
    total = len(count_result.scalars().all())

    conversation_responses = []
    for conv in conversations:
        last_msg_stmt = (
            select(Message)
            .where(Message.conversation_id == conv.id)
            .order_by(Message.created_at.desc())
            .limit(1)
        )
        last_msg_result = await db.execute(last_msg_stmt)
        last_message = last_msg_result.scalar_one_or_none()

        conversation_responses.append(
            ConversationResponse(
                id=conv.id,
                title=conv.title,
                created_at=conv.created_at,
                updated_at=conv.updated_at,
                last_message=last_message.content[:100] if last_message else None,
            )
        )

    return ConversationListResponse(
        conversations=conversation_responses,
        total=total,
        offset=offset,
        limit=limit,
    )


@router.get("/{conversation_id}", response_model=ConversationResponse)
async def get_conversation(
    conversation_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
) -> ConversationResponse:
    stmt = select(Conversation).where(Conversation.id == conversation_id)
    result = await db.execute(stmt)
    conversation = result.scalar_one_or_none()

    if not conversation:
        raise NotFoundError("Conversation", str(conversation_id))

    return ConversationResponse(
        id=conversation.id,
        title=conversation.title,
        created_at=conversation.created_at,
        updated_at=conversation.updated_at,
        last_message=None,
    )


@router.post("", response_model=ConversationResponse, status_code=201)
async def create_conversation(
    conversation_data: ConversationCreate | None = None,
    db: AsyncSession = Depends(get_db),
) -> ConversationResponse:
    conversation = Conversation(
        title=conversation_data.title if conversation_data else None,
    )
    db.add(conversation)
    await db.flush()
    await db.refresh(conversation)

    logger.info("conversation_created", conversation_id=str(conversation.id))

    return ConversationResponse(
        id=conversation.id,
        title=conversation.title,
        created_at=conversation.created_at,
        updated_at=conversation.updated_at,
        last_message=None,
    )