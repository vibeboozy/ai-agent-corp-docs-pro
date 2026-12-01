# ANCHOR: tests.conftest
# PURPOSE: Shared pytest fixtures
# Dependencies: pytest, pytest-asyncio, sqlalchemy
# CRITICAL: Provide common test fixtures
# DO: Use async fixtures for async tests
# DONT: Use production database for tests

import asyncio
from collections.abc import AsyncGenerator, Generator
from contextlib import asynccontextmanager
from typing import Any
from unittest.mock import MagicMock, patch, AsyncMock

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base, get_db
from app.main import app


TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"


@pytest.fixture(scope="session")
def event_loop() -> Generator[asyncio.AbstractEventLoop, None, None]:
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture(scope="function")
async def test_engine():
    engine = create_async_engine(
        TEST_DATABASE_URL,
        echo=False,
        poolclass=StaticPool,
    )

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    yield engine

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)

    await engine.dispose()


@pytest_asyncio.fixture(scope="function")
async def test_db(test_engine) -> AsyncGenerator[AsyncSession, None]:
    async_session = async_sessionmaker(
        test_engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )

    async with async_session() as session:
        yield session
        await session.rollback()


@pytest_asyncio.fixture(scope="function")
async def test_client(test_db: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    async def override_get_db() -> AsyncGenerator[AsyncSession, None]:
        yield test_db

    app.dependency_overrides[get_db] = override_get_db

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        yield client

    app.dependency_overrides.clear()


@pytest.fixture
def mock_llm_client() -> MagicMock:
    mock = MagicMock()
    mock.chat_completion = AsyncMock(return_value={
        "choices": [{"message": {"content": "Test response"}}]
    })
    mock.generate_response = AsyncMock(return_value="Test response")
    return mock


@pytest.fixture
def mock_embedding_client() -> MagicMock:
    mock = MagicMock()
    mock.generate_dense_embeddings = AsyncMock(return_value=[[0.1] * 1024])
    mock.generate_sparse_embeddings = AsyncMock(return_value=[{"indices": [1, 2], "values": [0.5, 0.5]}])
    mock.generate_hybrid_embeddings = AsyncMock(return_value=(
        [[0.1] * 1024],
        [{"indices": [1, 2], "values": [0.5, 0.5]}]
    ))
    return mock


@pytest.fixture
def mock_qdrant_service() -> MagicMock:
    mock = MagicMock()
    mock.search.return_value = [
        {
            "id": "test-id-1",
            "score": 0.95,
            "payload": {
                "text": "При наличии полной информации, РП назначается в течение 1 рабочего дня.",
                "metadata": {"document_title": "Проектная деятельность", "chunk_index": 0},
            },
        }
    ]
    mock.search_hybrid.return_value = [
        {
            "id": "test-id-1",
            "score": 0.9,
            "payload": {
                "text": "При наличии полной информации, РП назначается в течение 1 рабочего дня.",
                "metadata": {"document_title": "Проектная деятельность", "chunk_index": 0},
            },
        }
    ]
    mock.create_collection.return_value = True
    return mock


@pytest.fixture
def sample_document_text() -> str:
    return """
    Проектная деятельность Дирекции ИБ

    1. Общие положения
    Настоящий документ регулирует порядок организации проектной деятельности
    в Дирекции информационной безопасности.

    2. Роли в проекте
    2.1 Руководитель проекта (РП) назначается Координатором департамента.
    2.2 При наличии полной информации, РП назначается в течение 1 рабочего дня.
    2.3 Главный инженер проекта (ГИП) обеспечивает техническое руководство.

    3. Этапы проекта
    3.1 Инициация - определение целей и границ проекта.
    3.2 Планирование - разработка плана проекта.
    3.3 Исполнение - реализация запланированных работ.
    3.4 Мониторинг и контроль - отслеживание прогресса.
    3.5 Завершение - сдача результатов заказчику.
    """


@pytest.fixture
def sample_query() -> str:
    return "В какой срок назначается РП при наличии полной информации?"


@asynccontextmanager
async def _mock_rag_services(mock_llm_client, mock_embedding_client, mock_qdrant_service):
    with patch("app.services.rag.hyde_generator.llm_client", mock_llm_client), \
         patch("app.services.rag.answer_generator.llm_client", mock_llm_client), \
         patch("app.services.rag.reranker.llm_client", mock_llm_client), \
         patch("app.services.rag.hybrid_searcher.embedding_client", mock_embedding_client), \
         patch("app.services.rag.hybrid_searcher.qdrant_service", mock_qdrant_service):
        yield


@pytest_asyncio.fixture
async def mock_rag_services(mock_llm_client, mock_embedding_client, mock_qdrant_service):
    async with _mock_rag_services(mock_llm_client, mock_embedding_client, mock_qdrant_service) as ctx:
        yield ctx


@pytest_asyncio.fixture
async def test_client_with_mocks(
    test_db: AsyncSession,
    mock_llm_client: MagicMock,
    mock_embedding_client: MagicMock,
    mock_qdrant_service: MagicMock,
) -> AsyncGenerator[tuple[AsyncClient, MagicMock, MagicMock, MagicMock], None]:
    async def override_get_db() -> AsyncGenerator[AsyncSession, None]:
        yield test_db

    app.dependency_overrides[get_db] = override_get_db

    with patch("app.services.rag.hyde_generator.llm_client", mock_llm_client), \
         patch("app.services.rag.answer_generator.llm_client", mock_llm_client), \
         patch("app.services.rag.reranker.llm_client", mock_llm_client), \
         patch("app.services.rag.hybrid_searcher.embedding_client", mock_embedding_client), \
         patch("app.services.rag.hybrid_searcher.qdrant_service", mock_qdrant_service):

        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test",
        ) as client:
            yield client, mock_llm_client, mock_embedding_client, mock_qdrant_service

    app.dependency_overrides.clear()