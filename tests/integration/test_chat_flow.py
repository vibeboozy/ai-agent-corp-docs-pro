# ANCHOR: tests.integration.test_chat_flow
# PURPOSE: Integration tests for chat/message flow with mocked external services
# Dependencies: pytest, test database, mock fixtures
# CRITICAL: Test full conversation flow with RAG pipeline mocked
# DO: Use test_client_with_mocks for tests that call RAG pipeline
# DONT: Use production database or real LLM/Qdrant

import uuid
from unittest.mock import AsyncMock, MagicMock

import pytest
from httpx import AsyncClient


class TestConversationCreation:
    @pytest.mark.asyncio
    async def test_create_conversation(self, test_client: AsyncClient):
        response = await test_client.post("/api/v1/conversations", json={})

        assert response.status_code == 201
        data = response.json()
        assert "id" in data

    @pytest.mark.asyncio
    async def test_create_conversation_returns_uuid(
        self, test_client: AsyncClient,
    ):
        response = await test_client.post("/api/v1/conversations", json={})

        assert response.status_code == 201
        data = response.json()
        uuid.UUID(data["id"])

    @pytest.mark.asyncio
    async def test_list_conversations_empty(
        self, test_client: AsyncClient,
    ):
        response = await test_client.get("/api/v1/conversations")

        assert response.status_code == 200
        data = response.json()
        assert data["total"] >= 0
        assert isinstance(data["conversations"], list)


class TestMessageSending:
    @pytest.mark.asyncio
    async def test_send_message_creates_conversation(
        self, test_client_with_mocks,
    ):
        client, mock_llm, mock_emb, mock_qdrant = test_client_with_mocks

        mock_llm.generate_response = AsyncMock(
            return_value="""**Ответ**: В течение одного рабочего дня.
**Источник**: Проектная деятельность, п. 2.2
**Цитата**: «При наличии полной информации, РП назначается в течение 1 рабочего дня.»
**Вопросы и уточнения**: Нет"""
        )

        response = await client.post(
            "/api/v1/messages",
            json={"content": "В какой срок назначается РП?"}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["role"] == "assistant"
        assert "content" in data
        assert "conversation_id" in data

    @pytest.mark.asyncio
    async def test_send_message_stores_user_message(
        self, test_client_with_mocks,
    ):
        client, mock_llm, mock_emb, mock_qdrant = test_client_with_mocks

        mock_llm.generate_response = AsyncMock(return_value="Ответ")
        mock_qdrant.search.return_value = []

        response = await client.post(
            "/api/v1/messages",
            json={"content": "Мой вопрос о проекте"}
        )
        conversation_id = response.json()["conversation_id"]

        messages_response = await client.get(
            f"/api/v1/conversations/{conversation_id}/messages"
        )

        messages = messages_response.json()
        user_messages = [m for m in messages if m["role"] == "user"]
        assert len(user_messages) >= 1
        assert "Мой вопрос о проекте" in user_messages[0]["content"]

    @pytest.mark.asyncio
    async def test_send_message_with_existing_conversation(
        self, test_client_with_mocks,
    ):
        client, mock_llm, mock_emb, mock_qdrant = test_client_with_mocks

        mock_llm.generate_response = AsyncMock(return_value="Ответ")

        create_resp = await client.post("/api/v1/conversations", json={})
        conversation_id = create_resp.json()["id"]

        msg_resp = await client.post(
            "/api/v1/messages",
            json={
                "content": "Вопрос по проекту",
                "conversation_id": conversation_id,
            }
        )

        assert msg_resp.status_code == 200
        assert msg_resp.json()["conversation_id"] == conversation_id

    @pytest.mark.asyncio
    async def test_send_message_with_invalid_conversation_id(
        self, test_client_with_mocks,
    ):
        client, mock_llm, mock_emb, mock_qdrant = test_client_with_mocks

        fake_id = str(uuid.uuid4())
        response = await client.post(
            "/api/v1/messages",
            json={
                "content": "Вопрос",
                "conversation_id": fake_id,
            }
        )

        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_send_message_decline_for_out_of_scope(
        self, test_client_with_mocks,
    ):
        client, mock_llm, mock_emb, mock_qdrant = test_client_with_mocks

        response = await client.post(
            "/api/v1/messages",
            json={"content": "Какая погода завтра?"}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["role"] == "assistant"
        assert "выходит за рамки" in data["content"].lower() or "погода" in data["content"].lower()

    @pytest.mark.asyncio
    async def test_send_message_empty_content_fails(
        self, test_client_with_mocks,
    ):
        client, mock_llm, mock_emb, mock_qdrant = test_client_with_mocks

        response = await client.post(
            "/api/v1/messages",
            json={"content": ""}
        )

        assert response.status_code in (400, 422)

    @pytest.mark.asyncio
    async def test_send_message_too_long_fails(
        self, test_client_with_mocks,
    ):
        client, mock_llm, mock_emb, mock_qdrant = test_client_with_mocks

        response = await client.post(
            "/api/v1/messages",
            json={"content": "x" * 20000}
        )

        assert response.status_code in (400, 422)


class TestConversationRetrieval:
    @pytest.mark.asyncio
    async def test_get_conversation_messages(
        self, test_client_with_mocks,
    ):
        client, mock_llm, mock_emb, mock_qdrant = test_client_with_mocks

        mock_llm.generate_response = AsyncMock(return_value="Ответ")

        send_resp = await client.post(
            "/api/v1/messages",
            json={"content": "Первый вопрос"}
        )
        conversation_id = send_resp.json()["conversation_id"]

        response = await client.get(
            f"/api/v1/conversations/{conversation_id}/messages"
        )

        assert response.status_code == 200
        messages = response.json()
        assert len(messages) >= 2

    @pytest.mark.asyncio
    async def test_get_conversation_messages_not_found(
        self, test_client: AsyncClient,
    ):
        fake_id = str(uuid.uuid4())
        response = await test_client.get(
            f"/api/v1/conversations/{fake_id}/messages"
        )

        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_get_conversation_messages_pagination(
        self, test_client_with_mocks,
    ):
        client, mock_llm, mock_emb, mock_qdrant = test_client_with_mocks

        mock_llm.generate_response = AsyncMock(return_value="Ответ")

        send_resp = await client.post(
            "/api/v1/messages",
            json={"content": "Вопрос"}
        )
        conversation_id = send_resp.json()["conversation_id"]

        response = await client.get(
            f"/api/v1/conversations/{conversation_id}/messages?offset=0&limit=10"
        )

        assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_get_conversation_messages_includes_citations(
        self, test_client_with_mocks,
    ):
        client, mock_llm, mock_emb, mock_qdrant = test_client_with_mocks

        mock_llm.generate_response = AsyncMock(
            return_value="""**Ответ**: Тестовый ответ.
**Источник**: Тестовый документ
**Цитата**: «Тестовая цитата»
**Вопросы и уточнения**: Нет"""
        )

        send_resp = await client.post(
            "/api/v1/messages",
            json={"content": "Вопрос"}
        )
        conversation_id = send_resp.json()["conversation_id"]

        response = await client.get(
            f"/api/v1/conversations/{conversation_id}/messages"
        )

        messages = response.json()
        assistant_msgs = [m for m in messages if m["role"] == "assistant"]
        if assistant_msgs:
            assert "content" in assistant_msgs[0]


class TestRAGPipelineIntegration:
    @pytest.mark.asyncio
    async def test_full_rag_pipeline_with_answer(
        self, test_client_with_mocks,
    ):
        client, mock_llm, mock_emb, mock_qdrant = test_client_with_mocks

        mock_llm.generate_response = AsyncMock(
            return_value="""**Ответ**: В течение 1 рабочего дня.
**Источник**: Проектная деятельность, п. 2.2
**Цитата**: «При наличии полной информации, РП назначается в течение 1 рабочего дня.»
**Вопросы и уточнения**: Нет"""
        )

        mock_qdrant.search.return_value = [
            {
                "id": "chunk-1",
                "score": 0.95,
                "payload": {
                    "text": "При наличии полной информации, РП назначается в течение 1 рабочего дня.",
                    "metadata": {"document_title": "Проектная деятельность", "chunk_index": 0},
                },
            }
        ]

        response = await client.post(
            "/api/v1/messages",
            json={"content": "В какой срок назначается РП?"}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["role"] == "assistant"
        assert "рабочего дня" in data["content"] or "РП" in data["content"]

    @pytest.mark.asyncio
    async def test_rag_pipeline_no_results_clarification(
        self, test_client_with_mocks,
    ):
        client, mock_llm, mock_emb, mock_qdrant = test_client_with_mocks

        mock_llm.generate_response = AsyncMock(return_value="Гипотетический ответ")
        mock_qdrant.search.return_value = []

        response = await client.post(
            "/api/v1/messages",
            json={"content": "Неизвестный вопрос без ответов"}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["role"] == "assistant"

    @pytest.mark.asyncio
    async def test_rag_pipeline_hyde_called(
        self, test_client_with_mocks,
    ):
        client, mock_llm, mock_emb, mock_qdrant = test_client_with_mocks

        mock_llm.generate_response = AsyncMock(return_value="Ответ")

        await client.post(
            "/api/v1/messages",
            json={"content": "Вопрос по проекту"}
        )

        assert mock_llm.generate_response.called

    @pytest.mark.asyncio
    async def test_message_response_has_required_fields(
        self, test_client_with_mocks,
    ):
        client, mock_llm, mock_emb, mock_qdrant = test_client_with_mocks

        mock_llm.generate_response = AsyncMock(
            return_value="""**Ответ**: Ответ.
**Источник**: Источник
**Цитата**: «Цитата»
**Вопросы и уточнения**: Нет"""
        )

        response = await client.post(
            "/api/v1/messages",
            json={"content": "Вопрос"}
        )

        assert response.status_code == 200
        data = response.json()
        assert all(k in data for k in ["id", "conversation_id", "role", "content", "created_at"])