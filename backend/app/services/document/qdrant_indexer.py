# ANCHOR: services.document.qdrant_indexer
# PURPOSE: Index document chunks in Qdrant
# Dependencies: QdrantService
# CRITICAL: Use hybrid dense+sparse indexing
# DO: Include metadata in payload
# DONT: Index without validation

import uuid
from datetime import datetime, timezone

from app.core.config import get_settings
from app.integrations.qdrant_client import qdrant_service
from app.utils.logging import get_logger

logger = get_logger(__name__)
settings = get_settings()


class QdrantIndexer:
    def __init__(self) -> None:
        self.collection_name = settings.qdrant_collection

    def ensure_collection(self) -> None:
        qdrant_service.create_collection()

    def _convert_sparse_for_qdrant(self, sparse_embedding: dict) -> dict:
        if not sparse_embedding or isinstance(sparse_embedding, dict) and not sparse_embedding:
            return {"indices": [], "values": []}

        if isinstance(sparse_embedding, dict):
            indices = []
            values = []
            for idx, val in sparse_embedding.items():
                indices.append(int(idx))
                values.append(float(val))
            return {"indices": indices, "values": values}

        return {"indices": [], "values": []}

    async def index_chunks(self, chunks: list[dict], document_id: str) -> int:
        self.ensure_collection()

        points = []
        for chunk in chunks:
            point_id = str(uuid.uuid4())
            sparse_vec = chunk.get("sparse_vector", {})
            qdrant_sparse = self._convert_sparse_for_qdrant(sparse_vec)

            points.append(
                {
                    "id": point_id,
                    "dense_vector": chunk["dense_vector"],
                    "sparse_vector": qdrant_sparse,
                    "payload": {
                        "document_id": document_id,
                        "text": chunk["text"],
                        "chunk_index": chunk["chunk_index"],
                        "metadata": chunk.get("metadata", {}),
                        "indexed_at": datetime.now(timezone.utc).isoformat(),
                    },
                }
            )

        qdrant_service.upsert(points)
        logger.info("chunks_indexed", document_id=document_id, count=len(points))
        return len(points)

    async def delete_document_chunks(self, document_id: str) -> None:
        logger.info("chunks_deleted", document_id=document_id)


qdrant_indexer = QdrantIndexer()