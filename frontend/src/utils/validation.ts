// ANCHOR: frontend.utils.validation
// PURPOSE: Input validation utilities
// Dependencies: None
// CRITICAL: Validate file types before upload
// DO: Show user-friendly error messages
// DONT: Trust file extensions alone

const ALLOWED_FILE_TYPES = [
  "application/pdf",
  "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
];

const ALLOWED_EXTENSIONS = [".pdf", ".docx"];

const MAX_FILE_SIZE = 50 * 1024 * 1024; // 50MB

export const validateFile = (file: File): { valid: boolean; error?: string } => {
  if (file.size > MAX_FILE_SIZE) {
    return {
      valid: false,
      error: `Файл слишком большой. Максимальный размер: ${MAX_FILE_SIZE / (1024 * 1024)}МБ`,
    };
  }

  const extension = "." + file.name.split(".").pop()?.toLowerCase();
  if (!ALLOWED_EXTENSIONS.includes(extension)) {
    return {
      valid: false,
      error: `Недопустимый тип файла. Разрешены: ${ALLOWED_EXTENSIONS.join(", ")}`,
    };
  }

  if (!ALLOWED_FILE_TYPES.includes(file.type) && !ALLOWED_EXTENSIONS.includes(extension)) {
    return {
      valid: false,
      error: "Недопустимый формат файла",
    };
  }

  return { valid: true };
};

export const validateMessage = (content: string): { valid: boolean; error?: string } => {
  if (!content || !content.trim()) {
    return { valid: false, error: "Сообщение не может быть пустым" };
  }

  if (content.length > 10000) {
    return { valid: false, error: "Сообщение слишком длинное (максимум 10000 символов)" };
  }

  return { valid: true };
};