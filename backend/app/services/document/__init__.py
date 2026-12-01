# ANCHOR: services.document
# PURPOSE: Document processing services
# Dependencies: docling_client, text_chunker, embedding_generator, qdrant_indexer, document_uploader

from app.services.document.docling_client import docling_client
from app.services.document.document_uploader import process_document_upload
from app.services.document.embedding_generator import embedding_generator
from app.services.document.qdrant_indexer import qdrant_indexer
from app.services.document.text_chunker import text_chunker

__all__ = [
    "docling_client",
    "process_document_upload",
    "embedding_generator",
    "qdrant_indexer",
    "text_chunker",
]