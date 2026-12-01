# ANCHOR: tests.integration.test_document_flow
# PURPOSE: Integration tests for document processing flow
# Dependencies: pytest, mock Docling service
# CRITICAL: Test upload -> parse -> chunk -> index flow
# DO: Mock Docling service
# DONT: Upload real files in tests

import pytest
from unittest.mock import patch, AsyncMock, MagicMock
from httpx import AsyncClient


class TestDocumentUpload:
    @pytest.mark.asyncio
    async def test_upload_document_validation_invalid_type(
        self, test_client: AsyncClient,
    ):
        response = await test_client.post(
            "/api/v1/documents/upload",
            files={"file": ("test.txt", b"content", "text/plain")}
        )

        assert response.status_code == 400
        assert "Invalid file type" in response.json()["detail"]

    @pytest.mark.asyncio
    async def test_upload_document_invalid_extension(
        self, test_client: AsyncClient,
    ):
        response = await test_client.post(
            "/api/v1/documents/upload",
            files={"file": ("test.exe", b"content", "application/octet-stream")}
        )

        assert response.status_code == 400

    @pytest.mark.asyncio
    async def test_upload_docx_valid(
        self, test_client_with_mocks,
    ):
        client, mock_llm, mock_emb, mock_qdrant = test_client_with_mocks

        with patch(
            "app.api.v1.endpoints.documents.process_document_upload",
            new_callable=AsyncMock
        ) as mock_process:
            mock_process.return_value = {
                "status": "completed",
                "chunk_count": 10,
                "document_id": "test-doc-id",
            }

            response = await client.post(
                "/api/v1/documents/upload",
                files={
                    "file": (
                        "Проектная деятельность.docx",
                        b"PK\x03\x04fake docx content",
                        "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
                    )
                }
            )

            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "processing"

    @pytest.mark.asyncio
    async def test_upload_pdf_valid(
        self, test_client_with_mocks,
    ):
        client, mock_llm, mock_emb, mock_qdrant = test_client_with_mocks

        with patch(
            "app.services.document.document_uploader.process_document_upload",
            new_callable=AsyncMock
        ) as mock_process:
            mock_process.return_value = {
                "status": "completed",
                "chunk_count": 5,
            }

            response = await client.post(
                "/api/v1/documents/upload",
                files={
                    "file": (
                        "document.pdf",
                        b"%PDF-1.4",
                        "application/pdf"
                    )
                }
            )

            assert response.status_code == 200


class TestDocumentListing:
    @pytest.mark.asyncio
    async def test_list_documents_empty(
        self, test_client: AsyncClient,
    ):
        response = await test_client.get("/api/v1/documents")

        assert response.status_code == 200
        data = response.json()
        assert "total" in data
        assert "documents" in data
        assert isinstance(data["documents"], list)

    @pytest.mark.asyncio
    async def test_list_documents_pagination(
        self, test_client: AsyncClient,
    ):
        response = await test_client.get("/api/v1/documents?offset=0&limit=10")

        assert response.status_code == 200
        data = response.json()
        assert "total" in data


class TestDocumentDelete:
    @pytest.mark.asyncio
    async def test_delete_document_not_found(
        self, test_client: AsyncClient,
    ):
        import uuid
        fake_id = str(uuid.uuid4())
        response = await test_client.delete(f"/api/v1/documents/{fake_id}")

        assert response.status_code == 404


class TestDocumentProcessingPipeline:
    @pytest.mark.asyncio
    async def test_document_flow_upload_to_index(
        self, test_client_with_mocks,
    ):
        client, mock_llm, mock_emb, mock_qdrant = test_client_with_mocks

        with patch(
            "app.services.document.document_uploader.process_document_upload",
            new_callable=AsyncMock
        ) as mock_process:
            mock_process.return_value = {
                "status": "completed",
                "chunk_count": 10,
                "document_id": "new-doc-id",
            }

            response = await client.post(
                "/api/v1/documents/upload",
                files={
                    "file": (
                        "test.docx",
                        b"PK\x03\x04content",
                        "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
                    )
                }
            )

            assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_chunking_preserves_metadata(
        self,
    ):
        from app.services.document.text_chunker import TextChunker

        chunker = TextChunker()
        text = "Word " * 200
        metadata = {"document_title": "Тест", "section": "1"}

        chunks = chunker.chunk_text(text, metadata)

        assert len(chunks) > 0
        for chunk in chunks:
            assert chunk["metadata"]["document_title"] == "Тест"
            assert chunk["metadata"]["section"] == "1"

    @pytest.mark.asyncio
    async def test_embedding_generation_with_mock(
        self,
    ):
        from app.services.document.embedding_generator import EmbeddingGenerator

        mock_emb = MagicMock()
        mock_emb.generate_hybrid_embeddings = AsyncMock(
            return_value=([[0.1] * 1024], [{"indices": [1], "values": [0.5]}])
        )

        with patch(
            "app.services.document.embedding_generator.embedding_client",
            mock_emb
        ):
            generator = EmbeddingGenerator()
            chunks = [
                {"text": "Test chunk", "chunk_index": 0, "metadata": {}},
            ]

            result = await generator.generate_chunk_embeddings(chunks)

            assert len(result) == 1
            assert "dense_vector" in result[0]
            assert "sparse_vector" in result[0]