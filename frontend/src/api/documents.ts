// ANCHOR: frontend.api.documents
// PURPOSE: Document API functions
// Dependencies: apiClient, types
// CRITICAL: Upload files with correct content-type
// DO: Support file upload
// DONT: Send files as JSON

import { apiClient } from "./client";
import type {
  Document,
  DocumentUploadResponse,
  DocumentListResponse,
} from "../types/document";

export const documentsApi = {
  async uploadDocument(file: File): Promise<DocumentUploadResponse> {
    const formData = new FormData();
    formData.append("file", file);

    const response = await apiClient.post<DocumentUploadResponse>(
      "/documents/upload",
      formData,
      {
        headers: {
          "Content-Type": "multipart/form-data",
        },
      }
    );
    return response.data;
  },

  async listDocuments(
    offset = 0,
    limit = 20,
    status?: string
  ): Promise<DocumentListResponse> {
    const response = await apiClient.get<DocumentListResponse>("/documents", {
      params: { offset, limit, status },
    });
    return response.data;
  },

  async getDocument(documentId: string): Promise<Document> {
    const response = await apiClient.get<Document>(`/documents/${documentId}`);
    return response.data;
  },

  async deleteDocument(documentId: string): Promise<void> {
    await apiClient.delete(`/documents/${documentId}`);
  },
};