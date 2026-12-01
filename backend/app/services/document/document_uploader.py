# ANCHOR: services.document.document_uploader
# PURPOSE: Document upload and processing pipeline
# Dependencies: DoclingClient, TextChunker, EmbeddingGenerator, QdrantIndexer
# CRITICAL: Complete full pipeline: parse -> chunk -> embed -> index
# DO: Update document status throughout
# DONT: Index without successful parsing

import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db_context
from app.models.document import Document
from app.services.document.docling_client import docling_client
from app.services.document.embedding_generator import embedding_generator
from app.services.document.qdrant_indexer import qdrant_indexer
from app.services.document.text_chunker import text_chunker
from app.utils.logging import get_logger

logger = get_logger(__name__)


async def process_document_upload(
    document_id: uuid.UUID,
    file_content: bytes,
    filename: str,
) -> dict[str, Any]:
    async with get_db_context() as db:
        stmt = select(Document).where(Document.id == document_id)
        result = await db.execute(stmt)
        document = result.scalar_one_or_none()

        if not document:
            raise ValueError(f"Document {document_id} not found")

        document.status = "parsing"
        await db.commit()

        try:
            parsed = await docling_client.parse_document(
                file_content=file_content,
                filename=filename,
                mime_type=document.mime_type,
            )

            document.status = "chunking"
            await db.commit()

            chunks = text_chunker.chunk_document(
                parsed["text"],
                {
                    "document_id": str(document.id),
                    "document_title": document.title,
                    "page_count": parsed.get("page_count", 1),
                },
            )

            document.status = "embedding"
            await db.commit()

            chunks_with_embeddings = await embedding_generator.generate_chunk_embeddings(chunks)

            document.status = "indexing"
            await db.commit()

            chunk_count = await qdrant_indexer.index_chunks(chunks_with_embeddings, str(document.id))

            document.status = "completed"
            document.chunk_count = chunk_count
            document.indexed_at = datetime.now(timezone.utc)
            await db.commit()

            logger.info(
                "document_processed",
                document_id=str(document_id),
                chunk_count=chunk_count,
            )

            return {
                "status": "completed",
                "chunk_count": chunk_count,
            }

        except Exception as e:
            document.status = "failed"
            document.error_message = str(e)
            await db.commit()
            logger.error(
                "document_processing_failed",
                document_id=str(document_id),
                error=str(e),
            )
            raise