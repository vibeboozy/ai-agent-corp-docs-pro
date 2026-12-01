// ANCHOR: frontend.types.document
// PURPOSE: Document types
// Dependencies: None
// CRITICAL: Match backend Pydantic schemas

export interface Document {
  id: string;
  title: string;
  file_size: number;
  mime_type: string;
  status: "pending" | "uploaded" | "parsing" | "chunking" | "embedding" | "indexing" | "completed" | "failed";
  chunk_count: number | null;
  error_message: string | null;
  created_at: string;
  updated_at: string;
  indexed_at: string | null;
}

export interface DocumentUploadResponse {
  id: string;
  title: string;
  status: string;
  message: string;
}

export interface DocumentListResponse {
  documents: Document[];
  total: number;
  offset: number;
  limit: number;
}

export interface UploadDocumentParams {
  file: File;
}