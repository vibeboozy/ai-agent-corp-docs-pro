# ANCHOR: api.v1.endpoints.documents
# PURPOSE: Document upload and management endpoints
# Dependencies: Document model, document services
# CRITICAL: Validate file types by magic bytes
# DO: Track processing status
# DONT: Store file content in database

import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, File, Query, UploadFile
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.document import Document
from app.schemas import DocumentListResponse, DocumentResponse, DocumentUploadResponse
from app.services.document.document_uploader import process_document_upload
from app.utils.exceptions import NotFoundError, ValidationError
from app.utils.logging import get_logger
from app.utils.validators import validate_file_content, validate_file_extension

logger = get_logger(__name__)
router = APIRouter()

ALLOWED_EXTENSIONS = {".pdf", ".docx"}
MAX_FILE_SIZE = 50 * 1024 * 1024


@router.post("/upload", response_model=DocumentUploadResponse)
async def upload_document(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
) -> DocumentUploadResponse:
    if not validate_file_extension(file.filename or ""):
        raise ValidationError(
            f"Invalid file type. Allowed: {', '.join(ALLOWED_EXTENSIONS)}"
        )

    content = await file.read()

    if len(content) > MAX_FILE_SIZE:
        raise ValidationError(
            f"File too large. Maximum size: {MAX_FILE_SIZE // (1024 * 1024)}MB"
        )

    is_valid, error_msg = validate_file_content(content)
    if not is_valid:
        raise ValidationError(error_msg or "Invalid file content")

    document = Document(
        title=file.filename or "unknown",
        file_path=f"uploads/{uuid.uuid4()}/{file.filename}",
        file_size=len(content),
        mime_type=file.content_type or "application/octet-stream",
        status="uploaded",
    )
    db.add(document)
    await db.flush()
    await db.refresh(document)

    try:
        await process_document_upload(document.id, content, file.filename or "unknown")
        document.status = "processing"
        await db.commit()
    except Exception as e:
        document.status = "failed"
        document.error_message = str(e)
        await db.commit()
        logger.error("document_upload_error", document_id=str(document.id), error=str(e))

    return DocumentUploadResponse(
        id=document.id,
        title=document.title,
        status=document.status,
        message="Document uploaded successfully" if document.status == "processing" else f"Error: {document.error_message}",
    )


@router.get("", response_model=DocumentListResponse)
async def list_documents(
    db: AsyncSession = Depends(get_db),
    offset: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    status: str | None = None,
) -> DocumentListResponse:
    stmt = select(Document).order_by(Document.created_at.desc())
    count_stmt = select(Document)

    if status:
        stmt = stmt.where(Document.status == status)
        count_stmt = count_stmt.where(Document.status == status)

    result = await db.execute(stmt.offset(offset).limit(limit))
    count_result = await db.execute(count_stmt)

    documents = result.scalars().all()
    total = len(count_result.scalars().all())

    return DocumentListResponse(
        documents=[
            DocumentResponse(
                id=doc.id,
                title=doc.title,
                file_size=doc.file_size,
                mime_type=doc.mime_type,
                status=doc.status,
                chunk_count=doc.chunk_count,
                error_message=doc.error_message,
                created_at=doc.created_at,
                updated_at=doc.updated_at,
                indexed_at=doc.indexed_at,
            )
            for doc in documents
        ],
        total=total,
        offset=offset,
        limit=limit,
    )


@router.get("/{document_id}", response_model=DocumentResponse)
async def get_document(
    document_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
) -> DocumentResponse:
    stmt = select(Document).where(Document.id == document_id)
    result = await db.execute(stmt)
    document = result.scalar_one_or_none()

    if not document:
        raise NotFoundError("Document", str(document_id))

    return DocumentResponse(
        id=document.id,
        title=document.title,
        file_size=document.file_size,
        mime_type=document.mime_type,
        status=document.status,
        chunk_count=document.chunk_count,
        error_message=document.error_message,
        created_at=document.created_at,
        updated_at=document.updated_at,
        indexed_at=document.indexed_at,
    )


@router.delete("/{document_id}")
async def delete_document(
    document_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
) -> dict:
    stmt = select(Document).where(Document.id == document_id)
    result = await db.execute(stmt)
    document = result.scalar_one_or_none()

    if not document:
        raise NotFoundError("Document", str(document_id))

    await db.delete(document)
    await db.commit()

    logger.info("document_deleted", document_id=str(document_id))

    return {"message": "Document deleted successfully"}