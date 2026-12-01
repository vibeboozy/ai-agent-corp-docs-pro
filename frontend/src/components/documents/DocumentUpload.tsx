// ANCHOR: frontend.components.documents.DocumentUpload
// PURPOSE: Document upload component
// Dependencies: React
// CRITICAL: Validate file types before upload
// DO: Show upload progress
// DONT: Upload invalid files

import React, { useCallback, useState } from "react";
import { useUploadDocument } from "../../hooks/useDocuments";
import { validateFile } from "../../utils/validation";

export const DocumentUpload: React.FC = () => {
  const [dragActive, setDragActive] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const uploadMutation = useUploadDocument();

  const handleFile = useCallback(
    (file: File) => {
      const validation = validateFile(file);
      if (!validation.valid) {
        setError(validation.error || "Invalid file");
        return;
      }

      setError(null);
      uploadMutation.mutate(file);
    },
    [uploadMutation]
  );

  const handleDrag = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === "dragenter" || e.type === "dragover") {
      setDragActive(true);
    } else if (e.type === "dragleave") {
      setDragActive(false);
    }
  }, []);

  const handleDrop = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault();
      e.stopPropagation();
      setDragActive(false);

      const files = e.dataTransfer.files;
      if (files && files.length > 0) {
        handleFile(files[0]);
      }
    },
    [handleFile]
  );

  const handleInputChange = useCallback(
    (e: React.ChangeEvent<HTMLInputElement>) => {
      const files = e.target.files;
      if (files && files.length > 0) {
        handleFile(files[0]);
      }
    },
    [handleFile]
  );

  return (
    <div className="mb-6">
      <div
        className={`border-2 border-dashed rounded-lg p-8 text-center transition-colors ${
          dragActive ? "border-blue-500 bg-blue-50" : "border-gray-300"
        }`}
        onDragEnter={handleDrag}
        onDragLeave={handleDrag}
        onDragOver={handleDrag}
        onDrop={handleDrop}
      >
        <input
          type="file"
          id="file-upload"
          className="hidden"
          accept=".pdf,.docx"
          onChange={handleInputChange}
        />
        <label
          htmlFor="file-upload"
          className="cursor-pointer flex flex-col items-center"
        >
          <svg
            className="w-12 h-12 text-gray-400 mb-4"
            fill="none"
            stroke="currentColor"
            viewBox="0 0 24 24"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12"
            />
          </svg>
          <span className="text-gray-600">
            Перетащите файл или <span className="text-blue-600">выберите</span>
          </span>
          <span className="text-gray-400 text-sm mt-1">
            PDF, DOCX до 50МБ
          </span>
        </label>
      </div>

      {error && <p className="text-red-500 text-sm mt-2">{error}</p>}

      {uploadMutation.isPending && (
        <p className="text-blue-500 text-sm mt-2">Загрузка документа...</p>
      )}

      {uploadMutation.isSuccess && (
        <p className="text-green-500 text-sm mt-2">
          Документ загружен и обрабатывается
        </p>
      )}

      {uploadMutation.isError && (
        <p className="text-red-500 text-sm mt-2">
          Ошибка загрузки документа
        </p>
      )}
    </div>
  );
};