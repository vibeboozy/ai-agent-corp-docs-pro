# ANCHOR: tests.unit.test_rag
# PURPOSE: Unit tests for RAG pipeline components
# Dependencies: pytest, mock
# CRITICAL: Test hyde, search, rerank, answer generation
# DO: Mock external services
# DONT: Make real API calls

import pytest
from unittest.mock import MagicMock, patch, AsyncMock

from app.services.document.text_chunker import TextChunker
from app.services.rag.answer_generator import AnswerGenerator
from app.services.rag.hyde_generator import HyDEGenerator
from app.services.rag.hybrid_searcher import HybridSearcher
from app.services.rag.reranker import Reranker


class TestTextChunker:
    def setup_method(self):
        self.chunker = TextChunker()

    def test_chunk_text_basic(self):
        text = "word " * 300
        chunks = self.chunker.chunk_text(text)

        assert len(chunks) > 1
        assert all("text" in chunk for chunk in chunks)
        assert all("chunk_index" in chunk for chunk in chunks)

    def test_chunk_text_respects_chunk_size(self):
        text = "word " * 1000
        chunks = self.chunker.chunk_text(text)

        for chunk in chunks:
            word_count = len(chunk["text"].split())
            assert word_count <= 600

    def test_chunk_text_empty(self):
        chunks = self.chunker.chunk_text("")
        assert len(chunks) == 0

    def test_chunk_text_with_metadata(self):
        text = "word " * 100
        metadata = {"document_title": "Test", "section": "1"}
        chunks = self.chunker.chunk_text(text, metadata)

        assert all(chunk["metadata"]["document_title"] == "Test" for chunk in chunks)
        assert all(chunk["metadata"]["section"] == "1" for chunk in chunks)


class TestHyDEGenerator:
    @pytest.mark.asyncio
    async def test_generate_hypothetical_document(self):
        mock_llm = MagicMock()
        mock_llm.generate_response = AsyncMock(
            return_value="Гипотетический ответ: РП назначается в течение 1 рабочего дня."
        )

        with patch("app.services.rag.hyde_generator.llm_client", mock_llm):
            hyde = HyDEGenerator()
            result = await hyde.generate_hypothetical_document("В какой срок назначается РП?")

            assert result is not None
            assert len(result) > 0
            assert "РП" in result or "рабочего дня" in result
            mock_llm.generate_response.assert_called_once()

    @pytest.mark.asyncio
    async def test_rewrite_query_calls_llm(self):
        mock_llm = MagicMock()
        mock_llm.generate_response = AsyncMock(return_value="Переформулированный запрос")

        with patch("app.services.rag.hyde_generator.llm_client", mock_llm):
            hyde = HyDEGenerator()
            result = await hyde.rewrite_query("Обычный запрос")

            assert result == "Переформулированный запрос"

    @pytest.mark.asyncio
    async def test_hyde_fallback_on_llm_error(self):
        mock_llm = MagicMock()
        mock_llm.generate_response = AsyncMock(side_effect=Exception("LLM Error"))

        with patch("app.services.rag.hyde_generator.llm_client", mock_llm):
            hyde = HyDEGenerator()
            result = await hyde.generate_hypothetical_document("Запрос с ошибкой")

            assert result == "Запрос с ошибкой"


class TestHybridSearcher:
    @pytest.mark.asyncio
    async def test_search_returns_fused_results(self):
        mock_emb = MagicMock()
        mock_emb.generate_dense_embeddings = AsyncMock(return_value=[[0.1] * 1024])
        mock_emb.generate_sparse_embeddings = AsyncMock(return_value=[{"indices": [1, 2], "values": [0.5, 0.5]}])

        mock_qdrant = MagicMock()
        mock_qdrant.search.return_value = [
            {"id": "1", "score": 0.9, "payload": {"text": "Doc 1"}},
            {"id": "2", "score": 0.8, "payload": {"text": "Doc 2"}},
        ]
        mock_qdrant.search_hybrid.return_value = [
            {"id": "1", "score": 0.85, "payload": {"text": "Doc 1"}},
            {"id": "3", "score": 0.75, "payload": {"text": "Doc 3"}},
        ]

        with patch("app.services.rag.hybrid_searcher.embedding_client", mock_emb), \
             patch("app.services.rag.hybrid_searcher.qdrant_service", mock_qdrant):
            searcher = HybridSearcher()
            results = await searcher.search("Тестовый запрос", limit=5)

            assert len(results) > 0
            mock_emb.generate_dense_embeddings.assert_called_once()
            mock_emb.generate_sparse_embeddings.assert_called_once()

    @pytest.mark.asyncio
    async def test_search_with_alpha_parameter(self):
        mock_emb = MagicMock()
        mock_emb.generate_dense_embeddings = AsyncMock(return_value=[[0.1] * 1024])
        mock_emb.generate_sparse_embeddings = AsyncMock(return_value=[{"indices": [], "values": []}])

        mock_qdrant = MagicMock()
        mock_qdrant.search.return_value = []
        mock_qdrant.search_hybrid.return_value = []

        with patch("app.services.rag.hybrid_searcher.embedding_client", mock_emb), \
             patch("app.services.rag.hybrid_searcher.qdrant_service", mock_qdrant):
            searcher = HybridSearcher()
            results = await searcher.search("Запрос", alpha=0.3)

            assert isinstance(results, list)

    def test_reciprocal_rank_fusion(self):
        searcher = HybridSearcher()
        result_sets = [
            [{"id": "1", "score": 0.9}, {"id": "2", "score": 0.8}],
            [{"id": "2", "score": 0.85}, {"id": "3", "score": 0.75}],
        ]

        fused = searcher._reciprocal_rank_fusion(result_sets, k=60)

        assert len(fused) == 3
        ids = [r["id"] for r in fused]
        assert "1" in ids
        assert "2" in ids
        assert "3" in ids


class TestReranker:
    @pytest.mark.asyncio
    async def test_rerank_calls_llm(self):
        mock_llm = MagicMock()
        mock_llm.chat_completion = AsyncMock(return_value={
            "choices": [{"message": {"content": "0, 1, 2"}}]
        })

        with patch("app.services.rag.reranker.llm_client", mock_llm):
            reranker = Reranker()
            candidates = [
                {"id": "0", "payload": {"text": "Doc 0"}},
                {"id": "1", "payload": {"text": "Doc 1"}},
                {"id": "2", "payload": {"text": "Doc 2"}},
            ]
            result = await reranker.rerank("Запрос", candidates, top_k=2)

            assert len(result) == 2
            mock_llm.chat_completion.assert_called_once()

    @pytest.mark.asyncio
    async def test_rerank_fewer_candidates_than_topk(self):
        mock_llm = MagicMock()

        with patch("app.services.rag.reranker.llm_client", mock_llm):
            reranker = Reranker()
            candidates = [
                {"id": "0", "payload": {"text": "Doc 0"}},
                {"id": "1", "payload": {"text": "Doc 1"}},
            ]
            result = await reranker.rerank("Запрос", candidates, top_k=5)

            assert len(result) == 2

    @pytest.mark.asyncio
    async def test_rerank_invalid_llm_response_returns_default(self):
        mock_llm = MagicMock()
        mock_llm.chat_completion = AsyncMock(return_value={
            "choices": [{"message": {"content": "invalid"}}]
        })

        with patch("app.services.rag.reranker.llm_client", mock_llm):
            reranker = Reranker()
            candidates = [
                {"id": "0", "payload": {"text": "Doc 0"}},
                {"id": "1", "payload": {"text": "Doc 1"}},
                {"id": "2", "payload": {"text": "Doc 2"}},
            ]
            result = await reranker.rerank("Запрос", candidates, top_k=3)

            assert len(result) == 3


class TestAnswerGenerator:
    @pytest.mark.asyncio
    async def test_generate_answer_with_results(self):
        with patch("app.services.rag.answer_generator.llm_client") as mock_llm:
            mock_llm.generate_response = AsyncMock(
                return_value="""**Ответ**: В течение одного рабочего дня.
**Источник**: Тестовый документ, п. 2.2
**Цитата**: «При наличии полной информации, РП назначается в течение 1 рабочего дня.»
**Вопросы и уточнения**: Нет"""
            )

            generator = AnswerGenerator()
            search_results = [
                {
                    "id": "test-1",
                    "score": 0.9,
                    "payload": {
                        "text": "При наличии полной информации, РП назначается в течение 1 рабочего дня.",
                        "metadata": {"document_title": "Тестовый документ"},
                    },
                }
            ]

            result = await generator.generate_answer("Вопрос?", search_results)

            assert result["mode"] == "answer"
            assert "рабочего дня" in result["answer"]
            assert len(result["citations"]) == 1

    @pytest.mark.asyncio
    async def test_generate_answer_no_results(self):
        generator = AnswerGenerator()
        result = await generator.generate_answer("Вопрос?", [])

        assert result["mode"] == "clarification"
        assert "не найдено" in result["content"].lower()

    @pytest.mark.asyncio
    async def test_generate_error_response(self):
        with patch("app.services.rag.answer_generator.llm_client") as mock_llm:
            mock_llm.generate_response = AsyncMock(side_effect=Exception("API Error"))

            generator = AnswerGenerator()
            result = await generator.generate_answer("Вопрос?", [{"id": "test"}])

            assert result["mode"] == "error"

    @pytest.mark.asyncio
    async def test_parse_response_extracts_all_fields(self):
        with patch("app.services.rag.answer_generator.llm_client") as mock_llm:
            mock_llm.generate_response = AsyncMock(return_value="""**Ответ**: Тестовый ответ
**Источник**: Тестовый источник
**Цитата**: «Тестовая цитата»
**Вопросы и уточнения**: Нет""")

            generator = AnswerGenerator()
            search_results = [
                {"id": "1", "payload": {"text": "Text", "metadata": {"document_title": "Doc"}}}
            ]
            result = await generator.generate_answer("Вопрос?", search_results)

            assert "answer" in result
            assert "source" in result
            assert "quote" in result
            assert "clarification" in result
            assert "citations" in result