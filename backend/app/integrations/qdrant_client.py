# ANCHOR: integrations.qdrant_client
# PURPOSE: Qdrant vector store client for hybrid search
# Dependencies: qdrant_client
# CRITICAL: Use API key authentication
# DO: Validate vector dimensions before indexing
# DONT: Expose Qdrant publicly without auth

from typing import Any

from qdrant_client import QdrantClient as QClient
from qdrant_client.http import models as rest
from qdrant_client.http.exceptions import UnexpectedResponse

from app.core.config import get_settings
from app.utils.exceptions import ExternalServiceError
from app.utils.logging import get_logger

logger = get_logger(__name__)
settings = get_settings()


class QdrantService:
    def __init__(self) -> None:
        self.url = settings.qdrant_url
        self.api_key = settings.qdrant_api_key
        self.collection_name = settings.qdrant_collection
        self.vector_size = settings.embedding_dim
        self._client: QClient | None = None

    @property
    def client(self) -> QClient:
        if self._client is None:
            self._client = QClient(
                url=self.url,
                api_key=self.api_key,
                timeout=30,
            )
        return self._client

    def create_collection(self, force_recreate: bool = False) -> bool:
        try:
            collections = self.client.get_collections().collections
            exists = any(c.name == self.collection_name for c in collections)

            if exists and force_recreate:
                self.client.delete_collection(self.collection_name)
                exists = False

            if not exists:
                self.client.create_collection(
                    collection_name=self.collection_name,
                    vectors_config={
                        "dense": rest.VectorParams(
                            size=self.vector_size,
                            distance=rest.Distance.COSINE,
                        ),
                    },
                    sparse_vectors_config={
                        "sparse": rest.SparseVectorParams(),
                    },
                )
                logger.info("collection_created", collection=self.collection_name)
                return True
            return False
        except UnexpectedResponse as e:
            logger.error("qdrant_error", detail=str(e))
            raise ExternalServiceError("Qdrant", "Failed to create collection")

    def upsert(
        self,
        points: list[dict[str, Any]],
        wait: bool = True,
    ) -> None:
        try:
            self.client.upsert(
                collection_name=self.collection_name,
                points=[
                    rest.PointStruct(
                        id=p["id"],
                        vector={
                            "dense": p["dense_vector"],
                            "sparse": p.get("sparse_vector", {}),
                        },
                        payload=p.get("payload", {}),
                    )
                    for p in points
                ],
                wait=wait,
            )
        except Exception as e:
            logger.error("qdrant_upsert_error", detail=str(e))
            raise ExternalServiceError("Qdrant", "Failed to upsert points")

    def search(
        self,
        query_vector: list[float],
        limit: int = 10,
        query_filter: dict[str, Any] | None = None,
        search_params: dict[str, Any] | None = None,
        using: str = "dense",
    ) -> list[dict[str, Any]]:
        try:
            results = self.client.search(
                collection_name=self.collection_name,
                query_vector=(using, query_vector),
                limit=limit,
                query_filter=query_filter,
                search_params=search_params,
                with_payload=True,
            )
            return [
                {
                    "id": r.id,
                    "score": r.score,
                    "payload": r.payload,
                }
                for r in results
            ]
        except Exception as e:
            logger.error("qdrant_search_error", detail=str(e))
            raise ExternalServiceError("Qdrant", "Search failed")

    def _convert_sparse_vector(self, sparse_vector: dict[str, Any] | list[float]) -> dict[str, Any]:
        if isinstance(sparse_vector, list):
            indices = [i for i, v in enumerate(sparse_vector) if v != 0]
            values = [sparse_vector[i] for i in indices]
            return {"indices": indices, "values": values}
        return sparse_vector

    def search_sparse(
        self,
        sparse_vector: dict[str, Any] | list[float],
        limit: int = 10,
    ) -> list[dict[str, Any]]:
        try:
            converted = self._convert_sparse_vector(sparse_vector)
            sparse_query = rest.SparseVector(
                indices=converted.get("indices", []),
                values=converted.get("values", []),
            )
            named_sparse = rest.NamedSparseVector(
                name="sparse",
                vector=sparse_query,
            )
            results = self.client.search(
                collection_name=self.collection_name,
                query_vector=named_sparse,
                limit=limit,
                with_payload=True,
            )
            return [
                {
                    "id": r.id,
                    "score": r.score,
                    "payload": r.payload,
                }
                for r in results
            ]
        except Exception as e:
            logger.error("qdrant_sparse_search_error", detail=str(e))
            return []

    def search_hybrid(
        self,
        dense_vector: list[float],
        sparse_vector: dict[str, Any] | list[float],
        limit: int = 10,
        alpha: float = 0.7,
    ) -> list[dict[str, Any]]:
        try:
            dense_results = self.client.search(
                collection_name=self.collection_name,
                query_vector=("dense", dense_vector),
                limit=limit,
                with_payload=True,
            )

            sparse_results = self.search_sparse(sparse_vector, limit=limit)

            return self._hybrid_fusion(dense_results, sparse_results, alpha)
        except Exception as e:
            logger.error("qdrant_hybrid_search_error", detail=str(e))
            raise ExternalServiceError("Qdrant", "Hybrid search failed")

    def _hybrid_fusion(
        self,
        dense_results: list,
        sparse_results: list,
        alpha: float = 0.7,
    ) -> list[dict[str, Any]]:
        scores: dict[str, float] = {}

        for rank, r in enumerate(dense_results):
            doc_id = str(r.id)
            scores[doc_id] = scores.get(doc_id, 0) + alpha * (1 / (60 + rank + 1))

        for rank, r in enumerate(sparse_results):
            doc_id = str(r.id)
            scores[doc_id] = scores.get(doc_id, 0) + (1 - alpha) * (1 / (60 + rank + 1))

        sorted_ids = sorted(scores.keys(), key=lambda x: scores[x], reverse=True)

        id_to_result = {str(r.id): r for r in dense_results}
        id_to_result.update({str(r.id): r for r in sparse_results})

        fused = []
        for doc_id in sorted_ids:
            if doc_id in id_to_result:
                r = id_to_result[doc_id]
                fused.append({
                    "id": r.id,
                    "score": scores[doc_id],
                    "payload": r.payload,
                })

        return fused

    def delete(self, point_ids: list[str], wait: bool = True) -> None:
        try:
            self.client.delete(
                collection_name=self.collection_name,
                points_selector=rest.PointIdsList(points=point_ids),
                wait=wait,
            )
        except Exception as e:
            logger.error("qdrant_delete_error", detail=str(e))
            raise ExternalServiceError("Qdrant", "Delete failed")

    def count(self) -> int:
        try:
            result = self.client.get_collection(self.collection_name)
            return result.points_count
        except Exception as e:
            logger.error("qdrant_count_error", detail=str(e))
            return 0


qdrant_service = QdrantService()