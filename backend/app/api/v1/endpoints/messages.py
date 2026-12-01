# ANCHOR: api.v1.endpoints.messages
# PURPOSE: Chat message endpoints (POST /messages, GET /conversations/{id}/messages)
# Dependencies: Message model, Conversation model, agent services
# CRITICAL: Always return response in Ответ / Источник / Цитата / Вопросы format
# DO: Use RAG pipeline for all queries
# DONT: Allow direct LLM chat without retrieval

import json
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.conversation import Conversation, Message
from app.schemas import (
    ConversationCreate,
    MessageCreate,
    MessageResponse,
    MessageWithContext,
)
from app.services.agent.response_classifier import ResponseClassifier, classify_and_respond
from app.utils.exceptions import NotFoundError, ValidationError
from app.utils.logging import get_logger
from app.utils.validators import validate_message_content

logger = get_logger(__name__)
router = APIRouter()


@router.get("/conversations/{conversation_id}/messages")
async def get_conversation_messages(
    conversation_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
) -> list[MessageResponse]:
    conv_stmt = select(Conversation).where(Conversation.id == conversation_id)
    conv_result = await db.execute(conv_stmt)
    if not conv_result.scalar_one_or_none():
        raise NotFoundError("Conversation", str(conversation_id))

    stmt = (
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.created_at.asc())
        .offset(offset)
        .limit(limit)
    )
    result = await db.execute(stmt)
    messages = result.scalars().all()

    return [
        MessageResponse(
            id=msg.id,
            conversation_id=msg.conversation_id,
            role=msg.role,
            content=msg.content,
            citations=msg.citations,
            created_at=msg.created_at,
        )
        for msg in messages
    ]


@router.post("/messages", response_model=MessageResponse)
async def send_message(
    message_data: MessageCreate,
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    is_valid, error_msg = validate_message_content(message_data.content)
    if not is_valid:
        raise ValidationError(error_msg or "Invalid message content")

    conversation_id = message_data.conversation_id

    if conversation_id:
        conv_stmt = select(Conversation).where(Conversation.id == conversation_id)
        conv_result = await db.execute(conv_stmt)
        conversation = conv_result.scalar_one_or_none()
        if not conversation:
            raise NotFoundError("Conversation", str(conversation_id))
    else:
        conversation = Conversation()
        db.add(conversation)
        await db.flush()
        await db.refresh(conversation)
        conversation_id = conversation.id

    user_message = Message(
        conversation_id=conversation_id,
        role="user",
        content=message_data.content,
    )
    db.add(user_message)
    await db.flush()

    conversation.updated_at = datetime.now(timezone.utc)

    try:
        response_data = await classify_and_respond(message_data.content, db, conversation_id)

        citations_json = None
        if response_data.get("citations"):
            citations_json = json.dumps(response_data["citations"], ensure_ascii=False)

        assistant_message = Message(
            conversation_id=conversation_id,
            role="assistant",
            content=response_data["content"],
            citations=citations_json,
        )
        db.add(assistant_message)
        await db.flush()
        await db.refresh(assistant_message)

        logger.info(
            "message_response",
            conversation_id=str(conversation_id),
            message_id=str(assistant_message.id),
            mode=response_data.get("mode", "answer"),
        )

        return MessageResponse(
            id=assistant_message.id,
            conversation_id=assistant_message.conversation_id,
            role=assistant_message.role,
            content=assistant_message.content,
            citations=assistant_message.citations,
            created_at=assistant_message.created_at,
        )
    except Exception as e:
        logger.error("message_processing_error", error=str(e))

        error_response = Message(
            conversation_id=conversation_id,
            role="assistant",
            content="Произошла ошибка при обработке вашего запроса. Пожалуйста, попробуйте снова.",
            citations=None,
        )
        db.add(error_response)
        await db.flush()
        await db.refresh(error_response)

        return MessageResponse(
            id=error_response.id,
            conversation_id=error_response.conversation_id,
            role=error_response.role,
            content=error_response.content,
            citations=error_response.citations,
            created_at=error_response.created_at,
        )