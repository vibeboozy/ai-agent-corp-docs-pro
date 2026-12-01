# ANCHOR: tests.integration.test_rag_pipeline
# PURPOSE: Integration tests for RAG pipeline
# Dependencies: pytest, mock external services
# CRITICAL: Test full flow from query to answer
# DO: Mock LLM and Qdrant
# DONT: Use production services

import pytest
from unittest.mock import MagicMock, patch, AsyncMock


@pytest.mark.asyncio
async def test_rag_pipeline_full_flow(mock_qdrant_service, mock_embedding_client):
    from app.services.rag.hyde_generator import HyDEGenerator
    from app.services.rag.hybrid_searcher import HybridSearcher
    from app.services.rag.reranker import Reranker
    from app.services.rag.answer_generator import AnswerGenerator

    mock_qdrant_service.search.return_value = [
        {
            "id": "chunk-1",
            "score": 0.95,
            "payload": {
                "text": "При наличии полной информации, РП назначается в течение 1 рабочего дня.",
                "metadata": {"document_title": "Проектная деятельность", "chunk_index": 0},
            },
        }
    ]

    with patch("app.services.rag.hyde_generator.llm_client") as mock_llm:
        mock_llm.generate_response = AsyncMock(
            return_value="Гипотетический ответ: РП назначается в течение 1 рабочего дня."
        )

        hyde = HyDEGenerator()
        hyde_result = await hyde.rewrite_query("В какой срок назначается РП?")

        assert hyde_result is not None
        assert len(hyde_result) > 0

    with patch("app.services.rag.hybrid_searcher.embedding_client", mock_embedding_client):
        with patch("app.services.rag.hybrid_searcher.qdrant_service", mock_qdrant_service):
            searcher = HybridSearcher()
            results = await searcher.search("В какой срок назначается РП?")

            assert len(results) > 0
            assert "payload" in results[0]

    with patch("app.services.rag.reranker.llm_client") as mock_llm:
        mock_llm.generate_response = AsyncMock(return_value="0")

        reranker = Reranker()
        reranked = await reranker.rerank("В какой срок?", results, top_k=1)

        assert len(reranked) <= 1

    with patch("app.services.rag.answer_generator.llm_client") as mock_llm:
        mock_llm.generate_response = AsyncMock(
            return_value="""**Ответ**: В течение одного рабочего дня.
**Источник**: Проектная деятельность, п. 2.2
**Цитата**: «При наличии полной информации, РП назначается в течение 1 рабочего дня.»
**Вопросы и уточнения**: Нет"""
        )

        generator = AnswerGenerator()
        answer = await generator.generate_answer("В какой срок?", reranked)

        assert answer["mode"] == "answer"
        assert "рабочего дня" in answer["answer"]


@pytest.mark.asyncio
async def test_rag_pipeline_no_results_handling():
    from app.services.rag.answer_generator import AnswerGenerator

    with patch("app.services.rag.answer_generator.llm_client") as mock_llm:
        mock_llm.generate_response = AsyncMock(side_effect=Exception("API Error"))

        generator = AnswerGenerator()
        answer = await generator.generate_answer("Unknown query?", [])

        assert answer["mode"] == "clarification"
        assert "не найдено" in answer["content"].lower()