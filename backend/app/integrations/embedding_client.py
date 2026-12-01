# ANCHOR: integrations.embedding_client
# PURPOSE: Generate dense and sparse embeddings using bge-m3
# Dependencies: httpx
# CRITICAL: Validate embedding dimensions
# DO: Use batch processing for efficiency
# DONT: Send PII as embedding input

import asyncio
from typing import Any

import httpx

from app.core.config import get_settings
from app.core.security import mask_pii
from app.utils.exceptions import ExternalServiceError
from app.utils.logging import get_logger

logger = get_logger(__name__)
settings = get_settings()


class EmbeddingClient:
    def __init__(self) -> None:
        self.base_url = settings.embeddings_base_url
        self.api_key = settings.embeddings_api_key
        self.dense_model = settings.embeddings_dense_model
        self.sparse_model = settings.embeddings_sparse_model
        self.embedding_dim = settings.embedding_dim

    async def generate_dense_embeddings(
        self, texts: list[str], model: str | None = None
    ) -> list[list[float]]:
        return await self._generate_embeddings(
            texts, model or self.dense_model, "dense"
        )

    async def generate_sparse_embeddings(
        self, texts: list[str], model: str | None = None
    ) -> list[dict[str, Any]]:
        return await self._generate_embeddings(
            texts, model or self.sparse_model, "sparse"
        )

    async def _generate_embeddings(
        self, texts: list[str], model: str, embedding_type: str
    ) -> list[Any]:
        sanitized_texts = [mask_pii(text) if isinstance(text, str) else text for text in texts]

        batch_size = 25
        all_embeddings = []

        timeout = httpx.Timeout(300.0, connect=30.0)

        is_sparse = "sparse" in model.lower()

        for i in range(0, len(sanitized_texts), batch_size):
            batch = sanitized_texts[i:i + batch_size]
            payload = {
                "model": model,
                "input": batch,
            }

            try:
                async with httpx.AsyncClient(timeout=timeout, verify=False) as client:
                    headers = {"Authorization": f"Bearer {self.api_key}"} if self.api_key else {}
                    logger.info("embedding_batch", url=f"{self.base_url}/embeddings", model=model, batch_num=i // batch_size + 1, batch_size=len(batch))
                    response = await client.post(
                        f"{self.base_url}/embeddings",
                        json=payload,
                        headers=headers,
                    )
                    response.raise_for_status()
                    result = response.json()

                    embeddings = result.get("data", [])
                    for item in embeddings:
                        if not item:
                            continue
                        if is_sparse:
                            all_embeddings.append(item.get("sparse") or {})
                        else:
                            all_embeddings.append(item.get("embedding") or [])
            except httpx.HTTPStatusError as e:
                logger.error(
                    "embedding_http_error",
                    status=e.response.status_code,
                    detail=str(e),
                    type=embedding_type,
                    response_body=e.response.text[:500] if e.response.text else "",
                )
                raise ExternalServiceError("Embedding", "HTTP error occurred")
            except httpx.RequestError as e:
                logger.error("embedding_request_error", detail=str(e), type=embedding_type, url=self.base_url)
                raise ExternalServiceError("Embedding", "Request failed")

        return all_embeddings

    async def generate_hybrid_embeddings(
        self, texts: list[str]
    ) -> tuple[list[list[float]], list[dict[str, Any]]]:
        dense, sparse = await asyncio.gather(
            self.generate_dense_embeddings(texts),
            self.generate_sparse_embeddings(texts),
        )
        return dense, sparse


embedding_client = EmbeddingClient()