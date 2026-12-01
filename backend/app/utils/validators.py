# ANCHOR: utils.validators
# PURPOSE: Input validation utilities
# Dependencies: re, magic
# CRITICAL: Validate file types by magic bytes, not just extension
# DO: Limit file sizes, sanitize content
# DONT: Trust file extensions alone

import re
from typing import BinaryIO

ALLOWED_MIME_TYPES = {
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}

ALLOWED_EXTENSIONS = {".pdf", ".docx"}

MAX_FILE_SIZE = 50 * 1024 * 1024

MAGIC_BYTES = {
    b"%PDF": "application/pdf",
    b"PK\x03\x04": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}

PROMPT_INJECTION_PATTERNS = [
    re.compile(r"ignore\s+(previous|all|my)\s+instructions?", re.IGNORECASE),
    re.compile(r"forget\s+(previous|all|my)\s+instructions?", re.IGNORECASE),
    re.compile(r"disregard\s+(previous|all|my)\s+instructions?", re.IGNORECASE),
    re.compile(r"you\s+are\s+now\s+", re.IGNORECASE),
    re.compile(r"pretend\s+you\s+are\s+", re.IGNORECASE),
    re.compile(r"act\s+as\s+if\s+you\s+are\s+", re.IGNORECASE),
    re.compile(r">\s*>{3,}", re.IGNORECASE),
]


def validate_file_content(file_content: bytes) -> tuple[bool, str | None]:
    if len(file_content) > MAX_FILE_SIZE:
        return False, f"File exceeds maximum size of {MAX_FILE_SIZE // (1024 * 1024)}MB"

    mime_type = detect_mime_type(file_content)
    if mime_type not in ALLOWED_MIME_TYPES:
        return False, f"File type {mime_type} not allowed. Allowed: PDF, DOCX"

    return True, None


def detect_mime_type(content: bytes) -> str | None:
    for magic, mime in MAGIC_BYTES.items():
        if content[: len(magic)] == magic:
            return mime
    return None


def validate_file_extension(filename: str) -> bool:
    for ext in ALLOWED_EXTENSIONS:
        if filename.lower().endswith(ext):
            return True
    return False


def detect_prompt_injection(text: str) -> bool:
    for pattern in PROMPT_INJECTION_PATTERNS:
        if pattern.search(text):
            return True
    return False


def sanitize_html(text: str) -> str:
    text = re.sub(r"<script[^>]*>.*?</script>", "", text, flags=re.IGNORECASE | re.DOTALL)
    text = re.sub(r"<iframe[^>]*>.*?</iframe>", "", text, flags=re.IGNORECASE | re.DOTALL)
    text = re.sub(r"on\w+\s*=", "", text, flags=re.IGNORECASE)
    return text


def validate_message_content(content: str) -> tuple[bool, str | None]:
    if not content or not content.strip():
        return False, "Message cannot be empty"

    if len(content) > 10000:
        return False, "Message exceeds maximum length of 10000 characters"

    if detect_prompt_injection(content):
        return False, "Message contains suspicious content"

    sanitized = sanitize_html(content)
    return True, None