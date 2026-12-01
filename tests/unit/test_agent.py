# ANCHOR: tests.unit.test_agent
# PURPOSE: Unit tests for agent response logic
# Dependencies: pytest, mock
# CRITICAL: Test response classification
# DO: Test all four response modes
# DONT: Test with real LLM

import pytest
from unittest.mock import MagicMock, patch, AsyncMock


class TestResponseClassifier:
    @pytest.mark.asyncio
    async def test_decline_out_of_scope_query(self):
        from app.services.agent.response_classifier import ResponseClassifier

        classifier = ResponseClassifier()

        result = await classifier.classify_and_respond("Какая погода завтра?", MagicMock())

        assert result["mode"] == "decline"
        assert "выходит за рамки" in result["content"]

    @pytest.mark.asyncio
    async def test_decline_response_format(self):
        from app.services.agent.response_classifier import ResponseClassifier

        classifier = ResponseClassifier()
        result = classifier._decline_response("погода")

        assert "**Ответ**:" in result["content"]
        assert "**Источник**:" in result["content"]
        assert "**Цитата**:" in result["content"]
        assert "**Вопросы и уточнения**:" in result["content"]
        assert result["mode"] == "decline"
        assert result["citations"] == []

    @pytest.mark.asyncio
    async def test_out_of_scope_detection(self):
        from app.services.agent.response_classifier import ResponseClassifier

        classifier = ResponseClassifier()

        assert classifier._is_out_of_scope("кто ты") is True
        assert classifier._is_out_of_scope("что ты умеешь") is True
        assert classifier._is_out_of_scope("погода") is True
        assert classifier._is_out_of_scope("новости") is True
        assert classifier._is_out_of_scope("спорт") is True
        assert classifier._is_out_of_scope("поговорим") is True

    @pytest.mark.asyncio
    async def test_in_scope_query_does_not_trigger_decline(self):
        from app.services.agent.response_classifier import ResponseClassifier

        classifier = ResponseClassifier()

        assert classifier._is_out_of_scope("сроки проекта") is False
        assert classifier._is_out_of_scope("роль РП") is False
        assert classifier._is_out_of_scope("дирекция ИБ") is False

    @pytest.mark.asyncio
    async def test_answer_mode_with_search_results(self):
        from app.services.agent.response_classifier import ResponseClassifier

        mock_search_results = [
            {"id": "1", "score": 0.95, "payload": {"text": "Ответ на вопрос", "metadata": {}}},
            {"id": "2", "score": 0.85, "payload": {"text": "Дополнительная информация", "metadata": {}}},
        ]

        with patch("app.services.agent.response_classifier.hyde_generator") as mock_hyde:
            mock_hyde.rewrite_query = AsyncMock(return_value="гипотетический ответ")

            with patch("app.services.agent.response_classifier.hybrid_searcher") as mock_search:
                mock_search.search = AsyncMock(return_value=mock_search_results)

                with patch("app.services.agent.response_classifier.reranker") as mock_rerank:
                    mock_rerank.rerank = AsyncMock(return_value=mock_search_results)

                    with patch("app.services.agent.response_classifier.answer_generator") as mock_answer:
                        mock_answer.generate_answer = AsyncMock(return_value={
                            "content": "Сгенерированный ответ",
                            "mode": "answer",
                            "citations": [],
                        })

                        classifier = ResponseClassifier()
                        result = await classifier.classify_and_respond(
                            "Вопрос о проекте",
                            MagicMock()
                        )

                        assert result["mode"] == "answer"

    @pytest.mark.asyncio
    async def test_clarification_mode_when_results_unclear(self):
        from app.services.agent.response_classifier import ResponseClassifier

        mock_search_results = [
            {"id": "1", "score": 0.51, "payload": {"text": "Doc 1", "metadata": {"document_title": "Doc A"}}},
            {"id": "2", "score": 0.49, "payload": {"text": "Doc 2", "metadata": {"document_title": "Doc B"}}},
        ]

        with patch("app.services.agent.response_classifier.hyde_generator") as mock_hyde:
            mock_hyde.rewrite_query = AsyncMock(return_value="запрос")

            with patch("app.services.agent.response_classifier.hybrid_searcher") as mock_search:
                mock_search.search = AsyncMock(return_value=mock_search_results)

                with patch("app.services.agent.response_classifier.reranker") as mock_rerank:
                    mock_rerank.rerank = AsyncMock(return_value=mock_search_results)

                    classifier = ResponseClassifier()
                    result = await classifier.classify_and_respond(
                        "Вопрос",
                        MagicMock()
                    )

                    assert result["mode"] == "clarification"

    @pytest.mark.asyncio
    async def test_escalation_mode_when_no_results(self):
        from app.services.agent.response_classifier import ResponseClassifier

        with patch("app.services.agent.response_classifier.hyde_generator") as mock_hyde:
            mock_hyde.rewrite_query = AsyncMock(return_value="запрос")

            with patch("app.services.agent.response_classifier.hybrid_searcher") as mock_search:
                mock_search.search = AsyncMock(return_value=[])

                with patch("app.services.agent.response_classifier.create_escalation") as mock_escalate:
                    mock_escalate.return_value = {
                        "content": "Эскалация создана",
                        "mode": "escalation",
                        "citations": [],
                    }

                    classifier = ResponseClassifier()
                    result = await classifier.classify_and_respond(
                        "документ",
                        MagicMock()
                    )

                    assert result["mode"] == "escalation"
                    mock_escalate.assert_called_once()

    @pytest.mark.asyncio
    async def test_in_scope_query_triggers_rag(self):
        from app.services.agent.response_classifier import ResponseClassifier

        with patch("app.services.agent.response_classifier.hybrid_searcher") as mock_search:
            mock_search.search = AsyncMock(return_value=[])

            with patch("app.services.agent.response_classifier.create_escalation") as mock_escalate:
                mock_escalate.return_value = {
                    "content": "Эскалация создана",
                    "mode": "escalation",
                    "citations": [],
                }

                classifier = ResponseClassifier()
                result = await classifier.classify_and_respond(
                    "Какие сроки у проекта?",
                    MagicMock()
                )

                assert mock_search.search.called or mock_escalate.called

    @pytest.mark.asyncio
    async def test_is_clear_answer_with_similar_scores(self):
        from app.services.agent.response_classifier import ResponseClassifier

        classifier = ResponseClassifier()

        results_similar = [
            {"fused_score": 0.51},
            {"fused_score": 0.49},
        ]
        assert classifier._is_clear_answer(results_similar) is False

    @pytest.mark.asyncio
    async def test_is_clear_answer_with_dominant_score(self):
        from app.services.agent.response_classifier import ResponseClassifier

        classifier = ResponseClassifier()

        results_dominant = [
            {"fused_score": 0.9},
            {"fused_score": 0.3},
        ]
        assert classifier._is_clear_answer(results_dominant) is True

    @pytest.mark.asyncio
    async def test_is_clear_answer_single_result(self):
        from app.services.agent.response_classifier import ResponseClassifier

        classifier = ResponseClassifier()

        assert classifier._is_clear_answer([{"fused_score": 0.5}]) is True


class TestClarificationGenerator:
    def test_generate_clarification_for_vague_query(self):
        from app.services.agent.response_classifier import ResponseClassifier

        classifier = ResponseClassifier()

        clarifications = classifier._generate_clarification("Какие сроки?")

        assert len(clarifications) > 0
        assert any("срок" in c.lower() for c in clarifications)

    def test_generate_clarification_without_context_keywords(self):
        from app.services.agent.response_classifier import ResponseClassifier

        classifier = ResponseClassifier()

        clarifications = classifier._generate_clarification("Расскажи что-нибудь")

        assert len(clarifications) > 0
        assert any("разделу" in c.lower() or "уточн" in c.lower() for c in clarifications)

    def test_generate_clarification_max_three_questions(self):
        from app.services.agent.response_classifier import ResponseClassifier

        classifier = ResponseClassifier()

        clarifications = classifier._generate_clarification("Сроки?")

        assert len(clarifications) <= 3

    def test_generate_clarification_from_multiple_documents(self):
        from app.services.agent.response_classifier import ResponseClassifier

        classifier = ResponseClassifier()

        results = [
            {"payload": {"metadata": {"document_title": "Документ А"}}},
            {"payload": {"metadata": {"document_title": "Документ Б"}}},
            {"payload": {"metadata": {"document_title": "Документ В"}}},
        ]

        clarifications = classifier._generate_clarification_from_results("Вопрос", results)

        assert len(clarifications) > 0
        assert any("нескольким" in c.lower() or "документам" in c.lower() for c in clarifications)

    def test_clarification_response_format(self):
        from app.services.agent.response_classifier import ResponseClassifier

        classifier = ResponseClassifier()
        clarifications = ["Вопрос 1?", "Вопрос 2?"]
        result = classifier._clarification_response(clarifications)

        assert "**Ответ**:" in result["content"]
        assert "**Источник**:" in result["content"]
        assert "**Цитата**:" in result["content"]
        assert "**Вопросы и уточнения**:" in result["content"]
        assert "1. Вопрос 1?" in result["content"]
        assert "2. Вопрос 2?" in result["content"]
        assert result["mode"] == "clarification"
        assert result["clarifications"] == clarifications


class TestEscalationManager:
    @pytest.mark.asyncio
    async def test_create_escalation_returns_proper_response(self):
        from app.services.agent.escalation_manager import create_escalation

        mock_db = MagicMock()
        mock_db.add = MagicMock()
        mock_db.commit = AsyncMock()
        mock_db.refresh = AsyncMock()

        result = await create_escalation(
            user_question="Test question?",
            db=mock_db,
        )

        assert result["mode"] == "escalation"
        assert "не нашёл ответа" in result["content"]
        assert "передан специалистам" in result["content"]

    @pytest.mark.asyncio
    async def test_create_escalation_with_conversation_id(self):
        from app.services.agent.escalation_manager import create_escalation
        import uuid

        mock_db = MagicMock()
        mock_db.add = MagicMock()
        mock_db.commit = AsyncMock()
        mock_db.refresh = AsyncMock()

        conv_id = uuid.uuid4()
        result = await create_escalation(
            user_question="Test question?",
            db=mock_db,
            conversation_id=conv_id,
        )

        assert result["mode"] == "escalation"
        assert "escalation_id" in result


class TestKnowledgeBaseUpdater:
    @pytest.mark.asyncio
    async def test_check_expert_knowledge_cache_miss(self):
        from app.services.agent.knowledge_base_updater import check_expert_knowledge

        result = check_expert_knowledge("Совершенно новый вопрос?")

        assert result is False

    @pytest.mark.asyncio
    async def test_check_expert_knowledge_cache_hit(self):
        from app.services.agent import knowledge_base_updater
        from app.services.agent.knowledge_base_updater import check_expert_knowledge

        knowledge_base_updater._expert_knowledge_cache = [
            {"keywords": ["роль", " рп"]}
        ]

        result = check_expert_knowledge("Какая роль у РП?")

        assert result is True

        knowledge_base_updater._expert_knowledge_cache = []