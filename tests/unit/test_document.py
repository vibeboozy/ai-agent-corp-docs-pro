# ANCHOR: tests.unit.test_document
# PURPOSE: Unit tests for document processing
# Dependencies: pytest, mock
# CRITICAL: Test chunking, embedding generation
# DO: Mock embedding client
# DONT: Make real embedding API calls

import pytest
from unittest.mock import MagicMock, patch, AsyncMock

from app.services.document.text_chunker import TextChunker
from app.services.document.embedding_generator import EmbeddingGenerator
from app.services.document.docling_client import DoclingClient
from app.integrations.docling_service import DoclingService


class TestTextChunker:
    def setup_method(self):
        self.chunker = TextChunker()

    def test_chunk_document_preserves_structure(self):
        content = "Paragraph one.\n\nParagraph two."
        metadata = {"document_title": "Test Doc"}

        chunks = self.chunker.chunk_document(content, metadata)

        assert len(chunks) > 0
        assert all("metadata" in chunk for chunk in chunks)
        assert chunks[0]["metadata"]["document_title"] == "Test Doc"

    def test_chunk_document_empty_content(self):
        chunks = self.chunker.chunk_document("", {"doc": "test"})
        assert len(chunks) == 0


class TestEmbeddingGenerator:
    @pytest.mark.asyncio
    async def test_generate_chunk_embeddings(self):
        mock_embedding_client = MagicMock()
        mock_embedding_client.generate_hybrid_embeddings = AsyncMock(
            return_value=([[0.1] * 1024, [0.1] * 1024], [{"indices": [1], "values": [0.5]}, {"indices": [2], "values": [0.5]}])
        )

        with patch(
            "app.services.document.embedding_generator.embedding_client",
            mock_embedding_client
        ):
            generator = EmbeddingGenerator()
            chunks = [
                {"text": "Test chunk 1", "chunk_index": 0, "metadata": {}},
                {"text": "Test chunk 2", "chunk_index": 1, "metadata": {}},
            ]

            result = await generator.generate_chunk_embeddings(chunks)

            assert len(result) == 2
            assert "dense_vector" in result[0]
            assert "sparse_vector" in result[0]
            assert len(result[0]["dense_vector"]) == 1024

    def test_validate_embedding_dim_valid(self):
        generator = EmbeddingGenerator()
        assert generator.validate_embedding_dim([0.1] * 1024) is True

    def test_validate_embedding_dim_invalid(self):
        generator = EmbeddingGenerator()
        assert generator.validate_embedding_dim([0.1] * 512) is False


class TestDoclingClient:
    @pytest.mark.asyncio
    async def test_parse_document_small_uses_standard_method(self):
        mock_docling_service = MagicMock()
        mock_docling_service._get_page_count = AsyncMock(return_value=10)
        mock_docling_service.parse_document = AsyncMock(return_value={
            "text": "Test content",
            "page_count": 10,
            "metadata": {},
        })

        with patch("app.services.document.docling_client.docling_service", mock_docling_service):
            client = DoclingClient()
            result = await client.parse_document(b"test", "test.pdf", "application/pdf")

            assert result["text"] == "Test content"
            mock_docling_service.parse_document.assert_called_once()
            mock_docling_service.parse_document_in_chunks.assert_not_called()

    @pytest.mark.asyncio
    async def test_parse_document_large_uses_chunked_method(self):
        mock_docling_service = MagicMock()
        mock_docling_service._get_page_count = AsyncMock(return_value=50)
        mock_docling_service.parse_document_in_chunks = AsyncMock(return_value={
            "text": "Large document content",
            "page_count": 50,
            "metadata": {"chunked": True},
        })

        with patch("app.services.document.docling_client.docling_service", mock_docling_service):
            client = DoclingClient()
            result = await client.parse_document(b"test", "test.pdf", "application/pdf")

            assert result["text"] == "Large document content"
            mock_docling_service.parse_document_in_chunks.assert_called_once()
            mock_docling_service.parse_document.assert_not_called()

    @pytest.mark.asyncio
    async def test_parse_document_boundary_uses_standard_method(self):
        mock_docling_service = MagicMock()
        mock_docling_service._get_page_count = AsyncMock(return_value=40)
        mock_docling_service.parse_document = AsyncMock(return_value={
            "text": "Boundary content",
            "page_count": 40,
            "metadata": {},
        })

        with patch("app.services.document.docling_client.docling_service", mock_docling_service):
            client = DoclingClient()
            result = await client.parse_document(b"test", "test.pdf", "application/pdf")

            mock_docling_service.parse_document.assert_called_once()
            mock_docling_service.parse_document_in_chunks.assert_not_called()

    @pytest.mark.asyncio
    async def test_parse_document_just_over_threshold_uses_chunked(self):
        mock_docling_service = MagicMock()
        mock_docling_service._get_page_count = AsyncMock(return_value=41)
        mock_docling_service.parse_document_in_chunks = AsyncMock(return_value={
            "text": "Just over threshold",
            "page_count": 41,
            "metadata": {"chunked": True},
        })

        with patch("app.services.document.docling_client.docling_service", mock_docling_service):
            client = DoclingClient()
            result = await client.parse_document(b"test", "test.pdf", "application/pdf")

            mock_docling_service.parse_document_in_chunks.assert_called_once()
            mock_docling_service.parse_document.assert_not_called()


class TestDoclingService:
    @pytest.mark.asyncio
    async def test_parse_document_in_chunks_small_document(self):
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "document": {
                "text_content": "Small document content",
                "page_count": 5,
            },
            "page_count": 5,
        }
        mock_response.raise_for_status = MagicMock()

        mock_client = MagicMock()
        mock_client.post = AsyncMock(return_value=mock_response)
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=None)

        with patch("app.integrations.docling_service.httpx.AsyncClient", return_value=mock_client):
            service = DoclingService()
            result = await service.parse_document_in_chunks(b"test", "test.pdf", "application/pdf")

            assert result["text"] == "Small document content"
            assert result["page_count"] == 5

    @pytest.mark.asyncio
    async def test_parse_document_in_chunks_large_document_processes_in_batches(self):
        chunk1_response = MagicMock()
        chunk1_response.json.return_value = {
            "document": {
                "text_content": "Pages 1-40 content",
            },
            "page_count": 40,
        }
        chunk1_response.raise_for_status = MagicMock()

        chunk2_response = MagicMock()
        chunk2_response.json.return_value = {
            "document": {
                "text_content": "Pages 41-50 content",
            },
            "page_count": 10,
        }
        chunk2_response.raise_for_status = MagicMock()

        call_count = [0]

        async def mock_post(*args, **kwargs):
            call_count[0] += 1
            if call_count[0] == 1:
                return chunk1_response
            return chunk2_response

        mock_client = MagicMock()
        mock_client.post = mock_post
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=None)

        with patch("app.integrations.docling_service.httpx.AsyncClient", return_value=mock_client):
            service = DoclingService()
            service.max_pages_per_chunk = 40

            with patch.object(service, "_get_page_count", AsyncMock(return_value=50)):
                result = await service.parse_document_in_chunks(b"test", "test.pdf", "application/pdf")

                assert "Pages 1-40 content" in result["text"]
                assert "Pages 41-50 content" in result["text"]
                assert result["metadata"]["chunked"] is True
                assert call_count[0] == 2

    @pytest.mark.asyncio
    async def test_get_page_count_extracts_from_response(self):
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "page_count": 100,
            "document": {"text_content": "test"},
        }
        mock_response.raise_for_status = MagicMock()

        mock_client = MagicMock()
        mock_client.post = AsyncMock(return_value=mock_response)
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=None)

        with patch("app.integrations.docling_service.httpx.AsyncClient", return_value=mock_client):
            service = DoclingService()
            page_count = await service._get_page_count(b"test", "test.pdf", "application/pdf")

            assert page_count == 100

    @pytest.mark.asyncio
    async def test_get_page_count_handles_missing_page_count(self):
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "document": {"text_content": "test without page count"},
        }
        mock_response.raise_for_status = MagicMock()

        mock_client = MagicMock()
        mock_client.post = AsyncMock(return_value=mock_response)
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=None)

        with patch("app.integrations.docling_service.httpx.AsyncClient", return_value=mock_client):
            service = DoclingService()
            page_count = await service._get_page_count(b"test", "test.pdf", "application/pdf")

            assert page_count == 1

    @pytest.mark.asyncio
    async def test_get_page_count_handles_api_error(self):
        with patch("app.integrations.docling_service.httpx.AsyncClient") as mock_async_client:
            mock_async_client.side_effect = Exception("API Error")

            service = DoclingService()
            page_count = await service._get_page_count(b"test", "test.pdf", "application/pdf")

            assert page_count == 1