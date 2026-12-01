# ANCHOR: api.v1.endpoints.escalations
# PURPOSE: Support escalation endpoints
# Dependencies: Escalation model, knowledge base updater
# CRITICAL: Expert answers must update KB
# DO: Track escalation status
# DONT: Close escalation without KB update

import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.conversation import Message
from app.models.escalation import Escalation, EscalationStatus
from app.schemas import (
    EscalationAnswerRequest,
    EscalationListResponse,
    EscalationResponse,
)
from app.services.agent.knowledge_base_updater import add_to_knowledge_base
from app.utils.exceptions import NotFoundError
from app.utils.logging import get_logger

logger = get_logger(__name__)
router = APIRouter()


@router.get("", response_model=EscalationListResponse)
async def list_escalations(
    db: AsyncSession = Depends(get_db),
    offset: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    status: str | None = None,
) -> EscalationListResponse:
    stmt = select(Escalation).order_by(Escalation.created_at.desc())
    count_stmt = select(Escalation)

    if status:
        stmt = stmt.where(Escalation.status == status)
        count_stmt = count_stmt.where(Escalation.status == status)

    result = await db.execute(stmt.offset(offset).limit(limit))
    count_result = await db.execute(count_stmt)

    escalations = result.scalars().all()
    total = len(count_result.scalars().all())

    return EscalationListResponse(
        escalations=[
            EscalationResponse(
                id=esc.id,
                conversation_id=esc.conversation_id,
                user_question=esc.user_question,
                status=esc.status,
                expert_answer=esc.expert_answer,
                expert_name=esc.expert_name,
                created_at=esc.created_at,
                answered_at=esc.answered_at,
                closed_at=esc.closed_at,
                notes=esc.notes,
            )
            for esc in escalations
        ],
        total=total,
        offset=offset,
        limit=limit,
    )


@router.get("/conversation/{conversation_id}", response_model=EscalationListResponse)
async def get_conversation_escalations(
    conversation_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    status: str | None = None,
) -> EscalationListResponse:
    stmt = select(Escalation).where(Escalation.conversation_id == conversation_id)
    if status:
        stmt = stmt.where(Escalation.status == status)
    stmt = stmt.order_by(Escalation.created_at.desc())

    result = await db.execute(stmt)
    escalations = result.scalars().all()

    return EscalationListResponse(
        escalations=[
            EscalationResponse(
                id=esc.id,
                conversation_id=esc.conversation_id,
                user_question=esc.user_question,
                status=esc.status,
                expert_answer=esc.expert_answer,
                expert_name=esc.expert_name,
                created_at=esc.created_at,
                answered_at=esc.answered_at,
                closed_at=esc.closed_at,
                notes=esc.notes,
            )
            for esc in escalations
        ],
        total=len(escalations),
        offset=0,
        limit=len(escalations),
    )


@router.get("/{escalation_id}", response_model=EscalationResponse)
async def get_escalation(
    escalation_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
) -> EscalationResponse:
    stmt = select(Escalation).where(Escalation.id == escalation_id)
    result = await db.execute(stmt)
    escalation = result.scalar_one_or_none()

    if not escalation:
        raise NotFoundError("Escalation", str(escalation_id))

    return EscalationResponse(
        id=escalation.id,
        conversation_id=escalation.conversation_id,
        user_question=escalation.user_question,
        status=escalation.status,
        expert_answer=escalation.expert_answer,
        expert_name=escalation.expert_name,
        created_at=escalation.created_at,
        answered_at=escalation.answered_at,
        closed_at=escalation.closed_at,
        notes=escalation.notes,
    )


@router.post("/{escalation_id}/answer")
async def answer_escalation(
    escalation_id: uuid.UUID,
    answer_data: EscalationAnswerRequest,
    db: AsyncSession = Depends(get_db),
) -> EscalationResponse:
    stmt = select(Escalation).where(Escalation.id == escalation_id)
    result = await db.execute(stmt)
    escalation = result.scalar_one_or_none()

    if not escalation:
        raise NotFoundError("Escalation", str(escalation_id))

    escalation.expert_answer = answer_data.expert_answer
    escalation.expert_name = answer_data.expert_name
    escalation.status = EscalationStatus.ANSWERED.value
    escalation.answered_at = datetime.now(timezone.utc)

    if escalation.conversation_id:
        expert_message = Message(
            conversation_id=escalation.conversation_id,
            role="expert",
            content=f"Ответ эксперта ({answer_data.expert_name or 'Специалист'}):\n\n{answer_data.expert_answer}",
        )
        db.add(expert_message)
        logger.info(
            "expert_message_added_to_conversation",
            escalation_id=str(escalation_id),
            conversation_id=str(escalation.conversation_id),
        )

    await db.commit()
    await db.refresh(escalation)

    try:
        await add_to_knowledge_base(
            question=escalation.user_question,
            answer=answer_data.expert_answer,
            source_name=f"Expert: {answer_data.expert_name or 'Unknown'}",
        )
        logger.info("escalation_answered_and_indexed", escalation_id=str(escalation_id))
    except Exception as e:
        logger.error("kb_update_error", escalation_id=str(escalation_id), error=str(e))

    return EscalationResponse(
        id=escalation.id,
        conversation_id=escalation.conversation_id,
        user_question=escalation.user_question,
        status=escalation.status,
        expert_answer=escalation.expert_answer,
        expert_name=escalation.expert_name,
        created_at=escalation.created_at,
        answered_at=escalation.answered_at,
        closed_at=escalation.closed_at,
        notes=escalation.notes,
    )


@router.post("/close/{escalation_id}")
async def close_escalation(
    escalation_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
) -> EscalationResponse:
    stmt = select(Escalation).where(Escalation.id == escalation_id)
    result = await db.execute(stmt)
    escalation = result.scalar_one_or_none()

    if not escalation:
        raise NotFoundError("Escalation", str(escalation_id))

    escalation.status = EscalationStatus.CLOSED.value
    escalation.closed_at = datetime.now(timezone.utc)

    await db.commit()
    await db.refresh(escalation)

    logger.info("escalation_closed", escalation_id=str(escalation_id))

    return EscalationResponse(
        id=escalation.id,
        conversation_id=escalation.conversation_id,
        user_question=escalation.user_question,
        status=escalation.status,
        expert_answer=escalation.expert_answer,
        expert_name=escalation.expert_name,
        created_at=escalation.created_at,
        answered_at=escalation.answered_at,
        closed_at=escalation.closed_at,
        notes=escalation.notes,
    )