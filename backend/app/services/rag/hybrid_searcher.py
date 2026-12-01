# ANCHOR: services.rag.hybrid_searcher
# PURPOSE: Hybrid search (dense + sparse) with RRF fusion
# Dependencies: EmbeddingClient, QdrantService
# CRITICAL: Combine dense and sparse results using RRF
# DO: Use bge-m3 models for embeddings
# DONT: Use only dense OR only sparse

from typing import Any

from app.integrations.embedding_client import embedding_client
from app.integrations.qdrant_client import qdrant_service
from app.utils.logging import get_logger

logger = get_logger(__name__)


class HybridSearcher:
    RRF_K = 60

    async def search(
        self,
        query: str,
        limit: int = 10,
        alpha: float = 0.7,
    ) -> list[dict[str, Any]]:
        dense_embeddings = await embedding_client.generate_dense_embeddings([query])
        sparse_embeddings = await embedding_client.generate_sparse_embeddings([query])

        dense_results = qdrant_service.search(
            query_vector=dense_embeddings[0],
            limit=limit * 2,
        )

        sparse_results = qdrant_service.search_hybrid(
            dense_vector=dense_embeddings[0],
            sparse_vector=sparse_embeddings[0],
            limit=limit * 2,
            alpha=alpha,
        )

        fused_results = self._reciprocal_rank_fusion(
            [dense_results, sparse_results],
            k=self.RRF_K,
        )

        return fused_results[:limit]

    def _reciprocal_rank_fusion(
        self,
        result_sets: list[list[dict]],
        k: int = 60,
    ) -> list[dict]:
        scores: dict[str, float] = {}

        for results in result_sets:
            for rank, result in enumerate(results):
                doc_id = str(result["id"])
                score = 1 / (k + rank + 1)
                scores[doc_id] = scores.get(doc_id, 0) + score

        sorted_docs = sorted(scores.items(), key=lambda x: x[1], reverse=True)

        doc_id_to_result = {str(r["id"]): r for results in result_sets for r in results}

        fused = []
        for doc_id, score in sorted_docs:
            if doc_id in doc_id_to_result:
                result = doc_id_to_result[doc_id].copy()
                result["fused_score"] = score
                fused.append(result)

        return fused


hybrid_searcher = HybridSearcher()