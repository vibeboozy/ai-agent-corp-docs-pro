# ANCHOR: services.agent.escalation_manager
# PURPOSE: Handle escalation to support/experts
# Dependencies: Escalation model, database
# CRITICAL: Create escalation ticket for unanswerable questions
# DO: Store question for expert review
# DONT: Lose unanswerable questions

from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.escalation import Escalation, EscalationStatus
from app.utils.logging import get_logger

logger = get_logger(__name__)


async def create_escalation(
    user_question: str,
    db: AsyncSession,
    conversation_id: UUID | None = None,
    notes: str | None = None,
) -> dict:
    escalation = Escalation(
        conversation_id=conversation_id,
        user_question=user_question,
        status=EscalationStatus.PENDING.value,
        notes=notes,
    )

    db.add(escalation)
    await db.commit()
    await db.refresh(escalation)

    logger.info("escalation_created", escalation_id=str(escalation.id))

    return {
        "content": (
            "К сожалению, я не нашёл ответа на ваш вопрос в доступной базе знаний. "
            "Ваш вопрос передан специалистам для рассмотрения. Мы ответим вам в ближайшее время."
        ),
        "mode": "escalation",
        "escalation_id": str(escalation.id),
        "citations": [],
    }


async def get_escalation_status(
    escalation_id: UUID,
    db: AsyncSession,
) -> EscalationStatus | None:
    from sqlalchemy import select

    stmt = select(Escalation).where(Escalation.id == escalation_id)
    result = await db.execute(stmt)
    escalation = result.scalar_one_or_none()

    if not escalation:
        return None

    return EscalationStatus(escalation.status)


class EscalationManager:
    async def create(
        self,
        question: str,
        db: AsyncSession,
        conversation_id: UUID | None = None,
    ) -> dict:
        return await create_escalation(question, db, conversation_id)

    async def get_pending_count(self, db: AsyncSession) -> int:
        from sqlalchemy import func, select

        stmt = select(func.count()).select_from(Escalation).where(
            Escalation.status == EscalationStatus.PENDING.value
        )
        result = await db.execute(stmt)
        return result.scalar() or 0


escalation_manager = EscalationManager()