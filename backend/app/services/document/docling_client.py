# ANCHOR: services.document.docling_client
# PURPOSE: Document parsing using Docling service
# Dependencies: DoclingService
# CRITICAL: Handle OCR for scanned documents
# DO: Extract structured content, split large documents
# DONT: Load large files into memory

from typing import Any

from app.core.config import get_settings
from app.integrations.docling_service import docling_service
from app.utils.logging import get_logger

logger = get_logger(__name__)
settings = get_settings()


class DoclingClient:
    async def parse_document(
        self,
        file_content: bytes,
        filename: str,
        mime_type: str,
    ) -> dict[str, Any]:
        page_count = await self._get_page_count(file_content, filename, mime_type)

        if page_count > settings.docling_max_pages_per_chunk:
            logger.info("using_chunked_parsing", page_count=page_count, threshold=settings.docling_max_pages_per_chunk)
            result = await docling_service.parse_document_in_chunks(
                file_content=file_content,
                filename=filename,
                mime_type=mime_type,
            )
        else:
            result = await docling_service.parse_document(
                file_content=file_content,
                filename=filename,
                mime_type=mime_type,
            )

        return self._extract_text(result)

    async def _get_page_count(
        self,
        file_content: bytes,
        filename: str,
        mime_type: str,
    ) -> int:
        try:
            return await docling_service._get_page_count(file_content, filename, mime_type)
        except Exception:
            return 1

    def _extract_text(self, parsed_result: dict) -> dict[str, Any]:
        content_parts = []

        if "text" in parsed_result and parsed_result["text"]:
            return {
                "text": parsed_result["text"],
                "page_count": parsed_result.get("page_count", 1),
                "metadata": parsed_result.get("metadata", {}),
            }

        if "pages" in parsed_result:
            for page in parsed_result["pages"]:
                if "texts" in page:
                    for text_block in page["texts"]:
                        if "content" in text_block:
                            content_parts.append(text_block["content"])

        elif "elements" in parsed_result:
            for element in parsed_result["elements"]:
                if element.get("type") == "text":
                    content_parts.append(element.get("content", ""))

        elif "content" in parsed_result:
            content_parts.append(parsed_result["content"])

        full_text = "\n\n".join(content_parts)

        return {
            "text": full_text,
            "page_count": parsed_result.get("page_count", 1),
            "metadata": parsed_result.get("metadata", {}),
        }


docling_client = DoclingClient()