# ANCHOR: services.rag.hyde_generator
# PURPOSE: Query rewriting using HyDE paradigm
# Dependencies: LLMClient
# CRITICAL: Generate hypothetical document snippets
# DO: Use LLM to create plausible answer structure
# DONT: Return raw user query

from app.core.security import mask_pii
from app.integrations.llm_client import llm_client
from app.utils.logging import get_logger

logger = get_logger(__name__)

HYDE_PROMPT = """Ты — ассистент по корпоративным документам. 
Переформулируй следующий запрос так, как будто ты уже нашёл ответ в корпоративных документах.
Сгенерируй гипотетический фрагмент документа, который отвечал бы на этот запрос.

Запрос: {query}

Гипотетический фрагмент документа (на русском языке):"""


class HyDEGenerator:
    async def generate_hypothetical_document(self, query: str) -> str:
        sanitized_query = mask_pii(query)

        prompt = HYDE_PROMPT.format(query=sanitized_query)

        try:
            result = await llm_client.generate_response(
                prompt=prompt,
                system_prompt="Ты эксперт по корпоративным документам. Генерируй только один короткий гипотетический фрагмент.",
            )
            return result.strip()
        except Exception as e:
            logger.error("hyde_generation_error", error=str(e))
            return sanitized_query

    async def rewrite_query(self, query: str) -> str:
        return await self.generate_hypothetical_document(query)


hyde_generator = HyDEGenerator()