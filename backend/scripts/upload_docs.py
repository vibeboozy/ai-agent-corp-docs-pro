# ANCHOR: scripts.upload_docs
# PURPOSE: Batch upload corporate documents from docs/ folder
# Usage: python -m scripts.upload_docs

import asyncio
import os
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

os.environ.setdefault("ENV_FILE", str(Path(__file__).parent.parent / ".env"))

from sqlalchemy import select

from app.core.config import get_settings
from app.core.database import get_db_context, init_db
from app.integrations.docling_service import docling_service
from app.integrations.embedding_client import embedding_client
from app.integrations.qdrant_client import qdrant_service
from app.models.document import Document
from app.services.document.text_chunker import text_chunker
from app.utils.logging import configure_logging, get_logger

configure_logging()
logger = get_logger(__name__)
settings = get_settings()
logger.info("settings_loaded", embeddings_base_url=settings.embeddings_base_url)

DOCS_PATH = Path(__file__).parent.parent.parent / "docs"
ALLOWED_EXTENSIONS = {".docx", ".pdf"}


from app.services.document.embedding_generator import embedding_generator
from app.services.document.qdrant_indexer import qdrant_indexer


async def process_document(
    db,
    file_path: Path,
) -> dict:
    filename = file_path.name
    logger.info("processing_document", filename=filename)

    with open(file_path, "rb") as f:
        file_content = f.read()

    mime_type_map = {
        ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        ".pdf": "application/pdf",
    }
    mime_type = mime_type_map.get(file_path.suffix.lower(), "application/octet-stream")

    document = Document(
        title=filename,
        file_path=str(file_path),
        file_size=len(file_content),
        mime_type=mime_type,
        status="parsing",
    )
    db.add(document)
    await db.flush()
    await db.refresh(document)

    try:
        parsed = await docling_service.parse_document(
            file_content=file_content,
            filename=filename,
            mime_type=mime_type,
        )
        logger.info("document_parsed", filename=filename, page_count=parsed.get("page_count", 1))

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
        logger.info("document_chunked", filename=filename, chunk_count=len(chunks))

        document.status = "embedding"
        await db.commit()

        chunks_with_embeddings = await embedding_generator.generate_chunk_embeddings(chunks)

        document.status = "indexing"
        await db.commit()

        qdrant_service.create_collection()
        chunk_count = await qdrant_indexer.index_chunks(chunks_with_embeddings, str(document.id))

        document.status = "completed"
        document.chunk_count = chunk_count
        document.indexed_at = datetime.now(timezone.utc)
        await db.commit()

        logger.info(
            "document_processed",
            filename=filename,
            document_id=str(document.id),
            chunk_count=chunk_count,
        )

        return {
            "status": "completed",
            "filename": filename,
            "document_id": str(document.id),
            "chunk_count": chunk_count,
        }

    except Exception as e:
        document.status = "failed"
        document.error_message = str(e)
        await db.commit()
        logger.error(
            "document_processing_failed",
            filename=filename,
            document_id=str(document.id),
            error=str(e),
        )
        return {
            "status": "failed",
            "filename": filename,
            "document_id": str(document.id),
            "error": str(e),
        }


async def upload_all_documents() -> list[dict]:
    await init_db()

    doc_files = []
    for ext in ALLOWED_EXTENSIONS:
        doc_files.extend(DOCS_PATH.glob(f"*{ext}"))

    if not doc_files:
        logger.warning("no_documents_found", path=str(DOCS_PATH))
        return []

    logger.info("found_documents", count=len(doc_files), files=[f.name for f in doc_files])

    results = []
    async with get_db_context() as db:
        for file_path in sorted(doc_files):
            result = await process_document(db, file_path)
            results.append(result)

    return results


def main() -> None:
    print(f"AI Corporate Docs - Batch Document Uploader")
    print(f"=" * 50)
    print(f"Source directory: {DOCS_PATH}")
    print()

    results = asyncio.run(upload_all_documents())

    print()
    print(f"Results:")
    print(f"-" * 50)
    for result in results:
        status_icon = "[OK]" if result["status"] == "completed" else "[FAIL]"
        print(f"  {status_icon} {result['filename']}: {result['status']}")
        if result["status"] == "completed":
            print(f"      Document ID: {result['document_id']}")
            print(f"      Chunks: {result['chunk_count']}")
        else:
            print(f"      Error: {result.get('error', 'Unknown')}")

    completed = sum(1 for r in results if r["status"] == "completed")
    failed = sum(1 for r in results if r["status"] == "failed")
    print()
    print(f"Summary: {completed} succeeded, {failed} failed")


if __name__ == "__main__":
    main()