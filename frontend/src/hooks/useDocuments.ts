// ANCHOR: frontend.hooks.useDocuments
// PURPOSE: Document management hook
// Dependencies: React Query, api.documents
// CRITICAL: Handle file upload
// DO: Track document processing status
// DONT: Upload invalid file types

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { documentsApi } from "../api/documents";

export const useDocuments = (offset = 0, limit = 20, status?: string) => {
  return useQuery({
    queryKey: ["documents", offset, limit, status],
    queryFn: () => documentsApi.listDocuments(offset, limit, status),
  });
};

export const useDocument = (documentId: string | null) => {
  return useQuery({
    queryKey: ["document", documentId],
    queryFn: () => {
      if (!documentId) return Promise.resolve(null);
      return documentsApi.getDocument(documentId);
    },
    enabled: !!documentId,
  });
};

export const useUploadDocument = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (file: File) => documentsApi.uploadDocument(file),
    onSuccess: () => {
      queryClient.invalidateQueries({
        queryKey: ["documents"],
      });
    },
  });
};

export const useDeleteDocument = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (documentId: string) => documentsApi.deleteDocument(documentId),
    onSuccess: () => {
      queryClient.invalidateQueries({
        queryKey: ["documents"],
      });
    },
  });
};