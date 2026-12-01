# ANCHOR: core.security
# PURPOSE: Security utilities - password hashing, token validation, PII masking
# Dependencies: passlib, python-jose, re
# CRITICAL: Mask PII before LLM processing
# DO: Use bcrypt for passwords, RSA/PASETO for tokens
# DONT: Log or expose sensitive data

import re
from datetime import datetime, timedelta, timezone
from typing import Any

from jose import JWTError, jwt
from passlib.context import CryptContext

from app.core.config import get_settings

settings = get_settings()

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

FIO_PATTERN = re.compile(
    r"\b([А-ЯЁ][а-яё]+ [А-ЯЁ][а-яё]+( [А-ЯЁ][а-яё]+)?)\b"
)
EMAIL_PATTERN = re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b")
PHONE_PATTERN = re.compile(
    r"\b(\+?7|8)?[\s\-]?\(?[0-9]{3}\)?[\s\-]?[0-9]{3}[\s\-]?[0-9]{2}[\s\-]?[0-9]{2}\b"
)


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


def create_access_token(data: dict[str, Any], expires_delta: timedelta | None = None) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (
        expires_delta or timedelta(minutes=settings.access_token_expire_minutes)
    )
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, settings.secret_key, algorithm=settings.algorithm)


def decode_token(token: str) -> dict[str, Any] | None:
    try:
        return jwt.decode(token, settings.secret_key, algorithms=[settings.algorithm])
    except JWTError:
        return None


def mask_pii(text: str) -> str:
    if not text:
        return text

    masked = text
    masked = FIO_PATTERN.sub("[ФИО]", masked)
    masked = EMAIL_PATTERN.sub("[EMAIL]", masked)
    masked = PHONE_PATTERN.sub("[ТЕЛЕФОН]", masked)

    return masked


def mask_pii_in_dict(data: dict[str, Any]) -> dict[str, Any]:
    result = {}
    for key, value in data.items():
        if isinstance(value, str):
            result[key] = mask_pii(value)
        elif isinstance(value, dict):
            result[key] = mask_pii_in_dict(value)
        elif isinstance(value, list):
            result[key] = [
                mask_pii_in_dict(item) if isinstance(item, dict) else mask_pii(item) if isinstance(item, str) else item
                for item in value
            ]
        else:
            result[key] = value
    return result