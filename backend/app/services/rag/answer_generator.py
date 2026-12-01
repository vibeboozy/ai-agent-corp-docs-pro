# ANCHOR: services.rag.answer_generator
# PURPOSE: Generate answers using LLM with citations
# Dependencies: LLMClient
# CRITICAL: Follow answer template: Ответ / Источник / Цитата / Вопросы
# DO: Include source and exact quote
# DONT: Hallucinate or skip template sections

from app.core.security import mask_pii
from app.integrations.llm_client import llm_client
from app.utils.logging import get_logger

logger = get_logger(__name__)

ANSWER_GENERATION_PROMPT = """Ты — ИИ-ассистент по корпоративным документам.
Используй ТОЛЬКО предоставленный контекст для ответа. Не придумывай информацию.

{history_block}Контекст из документов:
{context}

Вопрос пользователя: {question}

Сгенерируй ответ строго по формату:
**Ответ**: [Краткий, точный и прямой ответ на вопрос]
**Источник**: [Название документа], [раздел/пункт]
**Цитата**: «[Дословный фрагмент из документа, подтверждающий ответ. Бери ТОЛЬКО полные предложения, НЕ обрезай слова на середине. Если нужный фрагмент длиннее доступного контекста, бери более короткую цитату из имеющегося контекста]»
[Если нужно уточнение, добавь его прямо в текст ответа после цитаты]"""


class AnswerGenerator:
    async def generate_answer(
        self,
        query: str,
        search_results: list[dict],
        conversation_history: str = "",
    ) -> dict:
        if not search_results:
            return self._generate_not_found_response(query)

        context_parts = []
        for i, result in enumerate(search_results[:3]):
            payload = result.get("payload", {})
            text = payload.get("text", "")
            metadata = payload.get("metadata", {})
            title = metadata.get("document_title", "Неизвестный документ")

            context_parts.append(
                f"[{i + 1}] Документ: {title}\nТекст: {text[:1500]}"
            )

        context = "\n\n".join(context_parts)
        sanitized_query = mask_pii(query)

        if conversation_history:
            history_block = f"Контекст беседы (для понимания уточнений):\n{conversation_history}\n\n"
        else:
            history_block = ""

        prompt = ANSWER_GENERATION_PROMPT.format(
            context=context,
            question=sanitized_query,
            history_block=history_block,
        )

        try:
            response = await llm_client.generate_response(
                prompt=prompt,
                system_prompt="Ты эксперт по корпоративным документам. Отвечай строго по шаблону.",
            )

            return self._parse_response(response, search_results[:3])

        except Exception as e:
            logger.error("answer_generation_error", error=str(e))
            return self._generate_error_response()

    def _strip_think_blocks(self, response: str) -> str:
        import re
        return re.sub(r'<think>.*?</think>\s*', '', response, flags=re.DOTALL).strip()

    def _fix_truncated_quote(self, quote: str) -> str:
        if not quote:
            return quote
        quote = quote.strip()
        if quote.endswith('»'):
            quote = quote[:-1].strip()
        last_word_patterns = [
            r'\s+\S{1,3}$',
            r'-\s*$',
        ]
        import re
        for pattern in last_word_patterns:
            if re.search(pattern, quote):
                match = re.search(pattern, quote)
                if match:
                    quote = quote[:match.start()].strip()
        if quote and not quote.endswith(('.', '!', '?', ':', ';', ',')):
            last_punct = max(
                quote.rfind(p) for p in ('.', '!', '?', '»')
            )
            if last_punct > 0:
                quote = quote[:last_punct + 1]
        return quote

    def _parse_response(
        self, response: str, sources: list[dict]
    ) -> dict:
        response = self._strip_think_blocks(response)

        answer = ""
        source = ""
        quote = ""
        clarification = "Нет"

        lines = response.split("\n")
        for line in lines:
            if line.startswith("**Ответ**:"):
                answer = line.replace("**Ответ**:", "").strip()
            elif line.startswith("**Источник**:"):
                source = line.replace("**Источник**:", "").strip()
            elif line.startswith("**Цитата**:"):
                quote = line.replace("**Цитата**:", "").strip()

        quote = self._fix_truncated_quote(quote)

        citations = [
            {
                "document": s.get("payload", {}).get("metadata", {}).get("document_title", "Unknown"),
                "text": s.get("payload", {}).get("text", "")[:200],
            }
            for s in sources
        ]

        return {
            "content": response,
            "answer": answer,
            "source": source,
            "quote": quote,
            "clarification": clarification,
            "citations": citations,
            "mode": "answer",
        }

    def _generate_not_found_response(self, query: str) -> dict:
        return {
            "content": (
                "**Ответ**: В доступной корпоративной документации не найдено "
                "подтверждения по данному вопросу. "
                "Уточните, пожалуйста, о каком именно аспекте проектной деятельности вы хотите узнать?\n"
                "**Источник**: —\n"
                "**Цитата**: —"
            ),
            "answer": "Информация не найдена",
            "source": "—",
            "quote": "—",
            "clarification": (
                "Уточните, пожалуйста, о каком именно аспекте "
                "проектной деятельности вы хотите узнать?"
            ),
            "citations": [],
            "mode": "clarification",
        }

    def _generate_error_response(self) -> dict:
        return {
            "content": (
                "**Ответ**: Произошла ошибка при обработке запроса. "
                "Попробуйте переформулировать вопрос.\n"
                "**Источник**: —\n"
                "**Цитата**: —"
            ),
            "answer": "Ошибка обработки",
            "source": "—",
            "quote": "—",
            "clarification": "Попробуйте переформулировать вопрос.",
            "citations": [],
            "mode": "error",
        }


answer_generator = AnswerGenerator()