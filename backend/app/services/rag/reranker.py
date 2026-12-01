# ANCHOR: services.rag.reranker
# PURPOSE: LLM-based reranking of search results
# Dependencies: LLMClient
# CRITICAL: Take top-N candidates and rerank
# DO: Return top-K results after reranking
# DONT: Return all candidates without reranking

from app.core.config import get_settings
from app.core.security import mask_pii
from app.integrations.llm_client import llm_client
from app.utils.logging import get_logger

logger = get_logger(__name__)
settings = get_settings()


class Reranker:
    def __init__(self) -> None:
        self.rerank_model = getattr(settings, "rerank_llm_model", settings.llm_model)

    async def rerank(
        self,
        query: str,
        candidates: list[dict],
        top_k: int = 5,
    ) -> list[dict]:
        if not candidates:
            return []

        if len(candidates) <= top_k:
            return candidates

        candidate_texts = "\n\n".join(
            [
                f"[{i}] {cand.get('payload', {}).get('text', '')[:500]}"
                for i, cand in enumerate(candidates)
            ]
        )

        rerank_prompt = f"""Оцени релевантность каждого фрагмента для запроса.
Запрос: {mask_pii(query)}

Фрагменты:
{candidate_texts}

Верни ТОЛЬКО список номеров фрагментов в порядке убывания релевантности (через запятую).
Пример ответа: 2, 0, 3, 1, 4
"""

        try:
            response = await llm_client.chat_completion(
                messages=[{"role": "user", "content": rerank_prompt}],
                system_prompt="Ты - ассистент для оценки релевантности документов. Верни только список номеров.",
                max_tokens=50,
            )
            result_text = response.get("choices", [{}])[0].get("message", {}).get("content", "")
            ranked_indices = self._parse_ranking_response(result_text, len(candidates))

            reranked = []
            for idx in ranked_indices[:top_k]:
                if 0 <= idx < len(candidates):
                    result = candidates[idx].copy()
                    result["rerank_position"] = len(reranked) + 1
                    reranked.append(result)

            return reranked

        except Exception as e:
            logger.error("reranking_error", error=str(e))
            return candidates[:top_k]

    def _parse_ranking_response(self, response: str, max_count: int) -> list[int]:
        try:
            parts = response.strip().split(",")
            indices = []
            for part in parts:
                part = part.strip().strip("[]")
                idx = int(part)
                if 0 <= idx < max_count:
                    indices.append(idx)
            return indices if indices else list(range(min(5, max_count)))
        except (ValueError, IndexError):
            return list(range(min(5, max_count)))


reranker = Reranker()