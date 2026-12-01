# ANCHOR: services.document.embedding_generator
# PURPOSE: Generate dense and sparse embeddings for chunks
# Dependencies: EmbeddingClient
# CRITICAL: Validate embedding dimensions
# DO: Use batch processing
# DONT: Send PII to embedding API

from app.core.config import get_settings
from app.integrations.embedding_client import embedding_client
from app.utils.logging import get_logger

logger = get_logger(__name__)
settings = get_settings()


class EmbeddingGenerator:
    def __init__(self) -> None:
        self.embedding_dim = settings.embedding_dim

    async def generate_chunk_embeddings(
        self, chunks: list[dict]
    ) -> list[dict]:
        texts = [chunk["text"] for chunk in chunks]

        dense_embeddings, sparse_embeddings = await embedding_client.generate_hybrid_embeddings(texts)

        for i, chunk in enumerate(chunks):
            chunk["dense_vector"] = dense_embeddings[i]
            chunk["sparse_vector"] = sparse_embeddings[i]

        return chunks

    def validate_embedding_dim(self, embedding: list[float]) -> bool:
        return len(embedding) == self.embedding_dim


embedding_generator = EmbeddingGenerator()