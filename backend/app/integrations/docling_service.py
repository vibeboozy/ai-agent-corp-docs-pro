# ANCHOR: integrations.docling_service
# PURPOSE: Docling service client for document parsing
# Dependencies: httpx
# CRITICAL: Handle OCR for scanned documents
# DO: Support DOCX and PDF parsing
# DONT: Load large files entirely into memory

import io
from typing import Any

import httpx

from app.core.config import get_settings
from app.utils.exceptions import ExternalServiceError
from app.utils.logging import get_logger

logger = get_logger(__name__)
settings = get_settings()


class DoclingService:
    def __init__(self) -> None:
        self.base_url = settings.docling_base_url
        self.timeout = settings.docling_timeout
        self.max_pages_per_chunk = settings.docling_max_pages_per_chunk

    async def parse_document(
        self,
        file_content: bytes,
        filename: str,
        mime_type: str,
    ) -> dict[str, Any]:
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                files = {
                    "files": (filename, io.BytesIO(file_content), mime_type),
                }

                response = await client.post(
                    f"{self.base_url}/v1/convert/file",
                    files=files,
                )
                response.raise_for_status()
                result_data = response.json()
                logger.info("convert_result", result_keys=list(result_data.keys()) if isinstance(result_data, dict) else "list", doc_keys=list(result_data.get("document", {}).keys()) if isinstance(result_data.get("document"), dict) else "not_dict")
                return self._convert_chunk_response(result_data, filename)
        except httpx.HTTPStatusError as e:
            error_detail = e.response.text
            logger.error(
                "docling_http_error",
                status=e.response.status_code,
                detail=str(e),
                response_body=error_detail[:500],
            )
            raise ExternalServiceError("Docling", f"Document parsing failed: {error_detail[:200]}")
        except httpx.RequestError as e:
            logger.error("docling_request_error", detail=str(e))
            raise ExternalServiceError("Docling", "Docling service unavailable")

    async def parse_document_in_chunks(
        self,
        file_content: bytes,
        filename: str,
        mime_type: str,
    ) -> dict[str, Any]:
        try:
            page_count = await self._get_page_count(file_content, filename, mime_type)

            if page_count <= self.max_pages_per_chunk:
                return await self.parse_document(file_content, filename, mime_type)

            logger.info("processing_document_in_chunks", page_count=page_count, chunk_size=self.max_pages_per_chunk)

            all_text_parts = []
            total_pages_processed = 0

            async with httpx.AsyncClient(timeout=self.timeout) as client:
                while total_pages_processed < page_count:
                    start_page = total_pages_processed + 1
                    end_page = min(start_page + self.max_pages_per_chunk - 1, page_count)

                    files = {
                        "files": (filename, io.BytesIO(file_content), mime_type),
                    }
                    data = {
                        "page_range": f"{start_page}-{end_page}",
                    }

                    response = await client.post(
                        f"{self.base_url}/v1/convert/file",
                        files=files,
                        data=data,
                    )
                    response.raise_for_status()
                    result_data = response.json()

                    chunk_result = self._convert_chunk_response(result_data, filename)
                    if chunk_result.get("text"):
                        all_text_parts.append(chunk_result["text"])

                    total_pages_processed = end_page

                    logger.info("chunk_processed", start_page=start_page, end_page=end_page, pages_processed=total_pages_processed)

            return {
                "text": "\n\n".join(all_text_parts),
                "page_count": page_count,
                "metadata": {"chunked": True, "chunks": (page_count + self.max_pages_per_chunk - 1) // self.max_pages_per_chunk},
            }

        except httpx.HTTPStatusError as e:
            error_detail = e.response.text
            logger.error(
                "docling_chunked_http_error",
                status=e.response.status_code,
                detail=str(e),
                response_body=error_detail[:500],
            )
            raise ExternalServiceError("Docling", f"Document parsing failed: {error_detail[:200]}")
        except httpx.RequestError as e:
            logger.error("docling_chunked_request_error", detail=str(e))
            raise ExternalServiceError("Docling", "Docling service unavailable")

    async def _get_page_count(
        self,
        file_content: bytes,
        filename: str,
        mime_type: str,
    ) -> int:
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                files = {
                    "files": (filename, io.BytesIO(file_content), mime_type),
                }
                data = {"pages": "0"}

                response = await client.post(
                    f"{self.base_url}/v1/convert/file",
                    files=files,
                    data=data,
                )
                response.raise_for_status()
                result_data = response.json()

                if isinstance(result_data, dict):
                    if "page_count" in result_data:
                        return result_data["page_count"]
                    if "metadata" in result_data and isinstance(result_data["metadata"], dict):
                        if "page_count" in result_data["metadata"]:
                            return result_data["metadata"]["page_count"]
                    if "document" in result_data and isinstance(result_data["document"], dict):
                        doc = result_data["document"]
                        if "page_count" in doc:
                            return doc["page_count"]
                        if "metadata" in doc and isinstance(doc["metadata"], dict):
                            return doc["metadata"].get("page_count", 1)

                return 1

        except Exception:
            return 1

    def _convert_chunk_response(self, chunk_result: dict, filename: str) -> dict[str, Any]:
        content_parts = []

        if isinstance(chunk_result, dict):
            if "document" in chunk_result:
                doc = chunk_result["document"]
                if isinstance(doc, dict):
                    if "text_content" in doc and doc["text_content"]:
                        content_parts.append(doc["text_content"])
                    elif "texts" in doc:
                        for text_item in doc["texts"]:
                            if isinstance(text_item, dict) and "text" in text_item:
                                content_parts.append(text_item["text"])
                            elif isinstance(text_item, str):
                                content_parts.append(text_item)
                    elif "content" in doc:
                        content_parts.append(doc["content"])
                    elif "md_content" in doc and doc["md_content"]:
                        content_parts.append(doc["md_content"])
            elif "documents" in chunk_result:
                for doc in chunk_result["documents"]:
                    if "text_content" in doc and doc["text_content"]:
                        content_parts.append(doc["text_content"])
                    elif "texts" in doc:
                        for text_item in doc["texts"]:
                            if isinstance(text_item, dict) and "text" in text_item:
                                content_parts.append(text_item["text"])
                            elif isinstance(text_item, str):
                                content_parts.append(text_item)
                    elif "content" in doc:
                        content_parts.append(doc["content"])
            elif "content" in chunk_result:
                content_parts.append(chunk_result["content"])
            elif "text" in chunk_result:
                content_parts.append(chunk_result["text"])

        full_text = "\n\n".join(content_parts)

        return {
            "text": full_text,
            "page_count": chunk_result.get("page_count", 1),
            "metadata": chunk_result.get("metadata", {}),
        }

    async def parse_pdf(
        self,
        file_content: bytes,
        filename: str,
    ) -> dict[str, Any]:
        return await self.parse_document(
            file_content,
            filename,
            "application/pdf",
        )

    async def parse_docx(
        self,
        file_content: bytes,
        filename: str,
    ) -> dict[str, Any]:
        return await self.parse_document(
            file_content,
            filename,
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        )


docling_service = DoclingService()