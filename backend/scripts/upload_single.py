# ANCHOR: scripts.upload_single
# PURPOSE: Upload a single document by path
# Usage: python -m scripts.upload_single <file_path>

import asyncio
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

os.environ.setdefault("ENV_FILE", str(Path(__file__).parent.parent / ".env"))

from app.core.config import get_settings
from app.core.database import get_db_context, init_db
from app.integrations.docling_service import docling_service
from app.integrations.embedding_client import embedding_client
from app.integrations.qdrant_client import qdrant_service
from app.models.document import Document
from app.services.document.text_chunker import text_chunker
from app.services.document.embedding_generator import embedding_generator
from app.services.document.qdrant_indexer import qdrant_indexer
from app.utils.logging import configure_logging, get_logger

configure_logging()
logger = get_logger(__name__)
settings = get_settings()

ALLOWED_EXTENSIONS = {".docx", ".pdf"}


async def process_single_document(file_path: Path) -> dict:
    filename = file_path.name
    
    if not file_path.exists():
        return {"status": "failed", "filename": filename, "error": "File not found"}
    
    if file_path.suffix.lower() not in ALLOWED_EXTENSIONS:
        return {
            "status": "failed",
            "filename": filename,
            "error": f"Unsupported extension. Allowed: {', '.join(ALLOWED_EXTENSIONS)}",
        }

    logger.info("processing_document", filename=filename, path=str(file_path))

    with open(file_path, "rb") as f:
        file_content = f.read()

    mime_type_map = {
        ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        ".pdf": "application/pdf",
    }
    mime_type = mime_type_map.get(file_path.suffix.lower(), "application/octet-stream")

    await init_db()

    async with get_db_context() as db:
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
            logger.info(
                "document_parsed", filename=filename, page_count=parsed.get("page_count", 1)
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
            logger.info("document_chunked", filename=filename, chunk_count=len(chunks))

            document.status = "embedding"
            await db.commit()

            chunks_with_embeddings = await embedding_generator.generate_chunk_embeddings(chunks)

            document.status = "indexing"
            await db.commit()

            qdrant_service.create_collection()
            chunk_count = await qdrant_indexer.index_chunks(
                chunks_with_embeddings, str(document.id)
            )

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


def main() -> None:
    if len(sys.argv) < 2:
        print("Usage: python -m scripts.upload_single <file_path>")
        print("Example: python -m scripts.upload_single ../docs/Пресейловая деятельность Дирекции ИБ.docx")
        sys.exit(1)

    file_path = Path(sys.argv[1]).resolve()

    print(f"AI Corporate Docs - Single Document Uploader")
    print(f"=" * 50)
    print(f"File: {file_path}")
    print()

    result = asyncio.run(process_single_document(file_path))

    print(f"Result:")
    print(f"-" * 50)
    status_icon = "[OK]" if result["status"] == "completed" else "[FAIL]"
    print(f"  {status_icon} {result['filename']}: {result['status']}")
    if result["status"] == "completed":
        print(f"      Document ID: {result['document_id']}")
        print(f"      Chunks: {result['chunk_count']}")
    else:
        print(f"      Error: {result.get('error', 'Unknown')}")

    sys.exit(0 if result["status"] == "completed" else 1)


if __name__ == "__main__":
    main()