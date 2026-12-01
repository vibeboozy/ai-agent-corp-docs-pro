# ANCHOR: core.config
# PURPOSE: Application configuration from environment variables
# Dependencies: pydantic-settings, BaseSettings
# CRITICAL: Validate all required env vars at startup
# DO: Use pydantic-settings for type-safe config
# DONT: Hardcode any secrets or connection strings

import os
from functools import lru_cache
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv
from pydantic_settings import BaseSettings, SettingsConfigDict

env_path = Path(__file__).parent.parent.parent / ".env"
if env_path.exists():
    load_dotenv(env_path, override=False)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # LLM Configuration
    llm_base_url: str = "http://localhost:8080/api/v1"
    llm_api_key: str = ""
    llm_model: str = "d-agent"
    rerank_llm_model: str = "bge-reranker"
    llm_temperature: float = 0.7
    llm_max_tokens: int = 500

    # Embeddings
    embeddings_base_url: str = "http://localhost:8080/api/v1"
    embeddings_api_key: str = ""
    embeddings_dense_model: str = "bge-m3-dense"
    embeddings_sparse_model: str = "bge-m3-sparse"
    embedding_dim: int = 1024

    # Qdrant
    qdrant_url: str = "http://localhost:6333"
    qdrant_api_key: str = ""
    qdrant_collection: str = "corporate_docs"

    # Docling
    docling_base_url: str = "http://localhost:5000"
    docling_timeout: int = 300
    docling_max_pages_per_chunk: int = 40

    # Database
    database_url: str = "postgresql://user:pass@localhost:5432/corporate_docs"

    # RAG
    chunk_size: int = 512
    chunk_overlap: int = 128

    # Server
    backend_host: str = "0.0.0.0"
    backend_port: int = 8000

    # Debug
    debug: bool = False

    # Security
    secret_key: str = "change-me-in-production"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30

    # CORS
    cors_allowed_origins: list[str] = ["http://localhost:3000"]

    # Rate limiting
    rate_limit_chat: int = 60
    rate_limit_documents_per_day: int = 10


@lru_cache
def get_settings() -> Settings:
    return Settings()