# ANCHOR: services.agent.clarification_handler
# PURPOSE: Generate clarifying questions
# Dependencies: LLMClient
# CRITICAL: Limit to 3 clarifying questions
# DO: Use conversation context
# DONT: Ask redundant questions

from typing import Any

from app.core.security import mask_pii
from app.integrations.llm_client import llm_client
from app.utils.logging import get_logger

logger = get_logger(__name__)

CLARIFICATION_PROMPT = """Ты — ассистент по корпоративным документам.
На основе неоднозначного запроса пользователя, задай до 3 уточняющих вопросов.

Запрос пользователя: {query}

Верни вопросы в формате:
1. [вопрос 1]
2. [вопрос 2]
3. [вопрос 3]

Если запрос достаточно конкретный, верни только "Нет"."""


class ClarificationHandler:
    async def generate_clarifications(
        self,
        query: str,
        context: list[dict[str, Any]] | None = None,
    ) -> list[str]:
        sanitized_query = mask_pii(query)

        prompt = CLARIFICATION_PROMPT.format(query=sanitized_query)

        try:
            response = await llm_client.generate_response(prompt=prompt)

            if "Нет" in response:
                return []

            questions = []
            for line in response.split("\n"):
                line = line.strip()
                if line and line[0].isdigit() and "." in line:
                    question = line.split(".", 1)[1].strip()
                    questions.append(question)

            return questions[:3]

        except Exception as e:
            logger.error("clarification_generation_error", error=str(e))
            return []

    async def generate_contextual_clarification(
        self,
        query: str,
        search_results: list[dict],
    ) -> list[str]:
        if not search_results:
            return await self.generate_clarifications(query)

        docs_found = [
            r.get("payload", {}).get("metadata", {}).get("document_title", "Неизвестный")
            for r in search_results
        ]

        if len(set(docs_found)) > 2:
            return [
                f"Ваш вопрос может относиться к нескольким документам: {', '.join(set(docs_found)[:2])}. "
                "Уточните, пожалуйста."
            ]

        return []


clarification_handler = ClarificationHandler()