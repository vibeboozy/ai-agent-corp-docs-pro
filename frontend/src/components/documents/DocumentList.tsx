// ANCHOR: frontend.components.documents.DocumentList
// PURPOSE: Document list component
// Dependencies: React, useDocuments
// CRITICAL: Show document status
// DO: Allow deletion
// DONT: Show sensitive metadata

import React from "react";
import { useDocuments, useDeleteDocument } from "../../hooks/useDocuments";
import { formatDate, formatFileSize } from "../../utils/format";

const statusLabels: Record<string, { label: string; color: string }> = {
  pending: { label: "Ожидает", color: "text-gray-500" },
  uploaded: { label: "Загружен", color: "text-blue-500" },
  parsing: { label: "Парсинг", color: "text-yellow-500" },
  chunking: { label: "Разбивка", color: "text-yellow-500" },
  embedding: { label: "Эмбеддинги", color: "text-purple-500" },
  indexing: { label: "Индексация", color: "text-indigo-500" },
  completed: { label: "Готов", color: "text-green-500" },
  failed: { label: "Ошибка", color: "text-red-500" },
};

export const DocumentList: React.FC = () => {
  const { data, isLoading, error } = useDocuments();
  const deleteMutation = useDeleteDocument();

  const handleDelete = (documentId: string) => {
    if (confirm("Удалить документ?")) {
      deleteMutation.mutate(documentId);
    }
  };

  if (isLoading) {
    return <div className="text-center text-gray-500 py-8">Загрузка...</div>;
  }

  if (error) {
    return <div className="text-red-500 py-8">Ошибка загрузки документов</div>;
  }

  if (!data?.documents.length) {
    return (
      <div className="text-center text-gray-500 py-8">
        Нет загруженных документов
      </div>
    );
  }

  return (
    <div className="bg-white rounded-lg shadow overflow-hidden">
      <table className="min-w-full divide-y divide-gray-200">
        <thead className="bg-gray-50">
          <tr>
            <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">
              Название
            </th>
            <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">
              Размер
            </th>
            <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">
              Статус
            </th>
            <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">
              Чанков
            </th>
            <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">
              Дата
            </th>
            <th className="px-4 py-3"></th>
          </tr>
        </thead>
        <tbody className="divide-y divide-gray-200">
          {data.documents.map((doc) => {
            const status = statusLabels[doc.status] || {
              label: doc.status,
              color: "text-gray-500",
            };

            return (
              <tr key={doc.id} className="hover:bg-gray-50">
                <td className="px-4 py-3 text-sm text-gray-900">{doc.title}</td>
                <td className="px-4 py-3 text-sm text-gray-500">
                  {formatFileSize(doc.file_size)}
                </td>
                <td className={`px-4 py-3 text-sm font-medium ${status.color}`}>
                  {status.label}
                </td>
                <td className="px-4 py-3 text-sm text-gray-500">
                  {doc.chunk_count ?? "-"}
                </td>
                <td className="px-4 py-3 text-sm text-gray-500">
                  {formatDate(doc.created_at)}
                </td>
                <td className="px-4 py-3 text-sm text-gray-500">
                  {doc.status === "completed" && (
                    <button
                      onClick={() => handleDelete(doc.id)}
                      className="text-red-500 hover:text-red-700"
                      disabled={deleteMutation.isPending}
                    >
                      Удалить
                    </button>
                  )}
                  {doc.status === "failed" && doc.error_message && (
                    <span
                      className="text-red-500 text-xs"
                      title={doc.error_message}
                    >
                      Ошибка
                    </span>
                  )}
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
};