# ANCHOR: services.agent.response_classifier
# PURPOSE: Classify query and decide agent behavior
# Dependencies: RAG services, agent services
# CRITICAL: Decide: answer / clarify / escalate / decline
# DO: Check in-scope, detect ambiguity
# DONT: Answer without retrieval

import uuid

from app.core.glossary import expand_abbreviations, expand_query_for_search
from app.services.agent.escalation_manager import create_escalation
from app.services.agent.knowledge_base_updater import check_expert_knowledge
from app.services.rag.answer_generator import answer_generator
from app.services.rag.hyde_generator import hyde_generator
from app.services.rag.hybrid_searcher import hybrid_searcher
from app.services.rag.reranker import reranker
from app.utils.logging import get_logger

logger = get_logger(__name__)

IN_SCOPE_KEYWORDS = [
    "проект", "роль", "срок", "дирекция", "документ",
    "регламент", "процесс", "этап", "согласование",
    "дирекция иб", "дирекция информационной безопасности",
    "дбрцт", "департамент бизнес-решений",
    "гип", "главный инженер проекта",
    "ам", "аккаунт-менеджер",
    "рсп", "руководитель сервисного проекта",
    "тз", "техническое задание",
    "ткп", "технико-коммерческое предложение",
    "км", "контрольная методика",
    "пми", "программа и методика испытаний",
    "psi", "приёмо-сдаточные испытания",
    "нмцк", "начальная максимальная цена",
]

OUT_OF_SCOPE_PATTERNS = [
    "погода", "новости", "спорт", "поговорим",
    "кто ты", "что ты умеешь", "твой возраст",
    "сколько будет", "вычисли", "посчитай", "2+2", "3+3",
    "какой язык", "какой год", "кто президент", "столица",
]


class ResponseClassifier:
    def __init__(self) -> None:
        self.rag_pipeline = RAGPipeline()

    async def classify_and_respond(self, query: str, db, conversation_id: uuid.UUID | None = None) -> dict:
        conversation_history = ""
        if conversation_id:
            from sqlalchemy import select
            from app.models.conversation import Message
            stmt = (
                select(Message)
                .where(Message.conversation_id == conversation_id)
                .order_by(Message.created_at.asc())
                .limit(10)
            )
            result = await db.execute(stmt)
            messages = result.scalars().all()
            if messages:
                history_parts = []
                for msg in messages[-5:]:
                    role = "Пользователь" if msg.role == "user" else "Ассистент"
                    history_parts.append(f"{role}: {msg.content[:200]}")
                conversation_history = "\n".join(history_parts)

        expanded_query = expand_query_for_search(query)

        if self._is_out_of_scope(expanded_query):
            return self._decline_response(expanded_query)

        if self._has_expert_answer(expanded_query):
            return await self.rag_pipeline.generate_response(expanded_query, conversation_history)

        hyde_query = await hyde_generator.rewrite_query(expanded_query)

        search_results = await hybrid_searcher.search(query=hyde_query, limit=15)

        if not search_results:
            clarification = self._generate_clarification(expanded_query)
            if clarification:
                return self._clarification_response(clarification)

            return await create_escalation(expanded_query, db, conversation_id)

        reranked = await reranker.rerank(expanded_query, search_results, top_k=5)

        if not self._is_clear_answer(reranked):
            clarification = self._generate_clarification_from_results(expanded_query, reranked)
            if clarification:
                return self._clarification_response(clarification)

        answer_result = await answer_generator.generate_answer(expanded_query, reranked, conversation_history)

        if self._is_no_answer_response(answer_result):
            return await create_escalation(expanded_query, db, conversation_id)

        return answer_result

    def _is_out_of_scope(self, query: str) -> bool:
        query_lower = query.lower()
        for pattern in OUT_OF_SCOPE_PATTERNS:
            if pattern in query_lower:
                return True
        return False

    def _is_no_answer_response(self, answer_result: dict) -> bool:
        content = answer_result.get("content", "").lower()
        answer_text = answer_result.get("answer", "").lower()

        if answer_text in ["информация не найдена", "ответ не найден", ""]:
            return True

        no_answer_phrases = [
            "не найдено подтверждения",
            "не найдена информация",
            "не содержится",
            "нет информации",
            "не указано",
            "не найден",
            "невозможно определить",
            "не представляется возможным",
            "отсутствует",
            "раскрывается",
        ]
        for phrase in no_answer_phrases:
            if phrase in content:
                return True

        if "конкретный" in content and "не указан" in content:
            return True

        return False

    def _has_expert_answer(self, query: str) -> bool:
        return check_expert_knowledge(query)

    def _is_clear_answer(self, results: list[dict]) -> bool:
        if len(results) < 2:
            return True

        scores = [r.get("fused_score", 0) for r in results]
        if scores[0] > scores[1] * 1.2:
            return True

        return False

    def _generate_clarification(self, query: str) -> list[str]:
        clarifications = []
        query_lower = query.lower()

        if "срок" in query_lower and not any(k in query_lower for k in ["рабочий", "день", "неделя"]):
            clarifications.append("Уточните, пожалуйста, о каких сроках идёт речь (рабочие дни, календарные дни)?")

        if not any(k in query_lower for k in IN_SCOPE_KEYWORDS):
            clarifications.append("Уточните, пожалуйста, к какому разделу относится ваш вопрос: проектная деятельность, ИБ, или другой?")

        return clarifications[:3]

    def _generate_clarification_from_results(
        self, query: str, results: list[dict]
    ) -> list[str]:
        clarifications = []
        query_lower = query.lower()

        documents = {}
        for r in results:
            doc_title = r.get("payload", {}).get("metadata", {}).get("document_title", "")
            if doc_title:
                documents[doc_title] = r.get("fused_score", 0)

        if len(documents) > 1:
            top_doc = max(documents.items(), key=lambda x: x[1])
            top_doc_name = top_doc[0].lower()

            query_doc_mappings = {
                "дирекция иб": "дирекция иб",
                "дирекции иб": "дирекция иб",
                "дбрцт": "дбрцт",
                "тех дирекц": "тех дирекц",
            }

            for query_keyword, doc_keyword in query_doc_mappings.items():
                if query_keyword in query_lower:
                    if doc_keyword in top_doc_name:
                        return []
                    break
            else:
                clarifications.append(
                    f"Ваш вопрос может относиться к нескольким документам: {', '.join(list(documents.keys())[:2])}. "
                    "Уточните, пожалуйста, о каком именно документе идёт речь?"
                )

        return clarifications[:3]

    def _decline_response(self, query: str) -> dict:
        return {
            "content": (
                "Этот вопрос выходит за рамки моей базы знаний по корпоративным документам. "
                "Я специализируюсь на вопросах проектной деятельности, информационной безопасности и корпоративного управления. "
                "Попробуйте задать вопрос из этих областей."
            ),
            "mode": "decline",
            "citations": [],
        }

    def _clarification_response(self, clarifications: list[str]) -> dict:
        return {
            "content": clarifications[0] if len(clarifications) == 1 else "\n".join(clarifications),
            "mode": "clarification",
            "clarifications": clarifications,
            "citations": [],
        }


class RAGPipeline:
    async def generate_response(self, query: str, conversation_history: str = "") -> dict:
        hyde_query = await hyde_generator.rewrite_query(query)
        search_results = await hybrid_searcher.search(query=hyde_query, limit=10)
        reranked = await reranker.rerank(query, search_results, top_k=5)
        return await answer_generator.generate_answer(query, reranked, conversation_history)


response_classifier = ResponseClassifier()


async def classify_and_respond(query: str, db, conversation_id: uuid.UUID | None = None) -> dict:
    return await response_classifier.classify_and_respond(query, db, conversation_id)