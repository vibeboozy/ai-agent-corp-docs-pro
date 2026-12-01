# ANCHOR: schemas.document
# PURPOSE: Pydantic schemas for document API
# Dependencies: pydantic, uuid, datetime
# CRITICAL: Validate file types and sizes
# DO: Support DOCX and PDF only

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class DocumentUploadResponse(BaseModel):
    id: UUID
    title: str
    status: str
    message: str


class DocumentResponse(BaseModel):
    id: UUID
    title: str
    file_size: int
    mime_type: str
    status: str
    chunk_count: int | None = None
    error_message: str | None = None
    created_at: datetime
    updated_at: datetime
    indexed_at: datetime | None = None

    model_config = {"from_attributes": True}


class DocumentListResponse(BaseModel):
    documents: list[DocumentResponse]
    total: int
    offset: int
    limit: int