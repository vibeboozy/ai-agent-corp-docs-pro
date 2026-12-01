# ANCHOR: api.v1.endpoints.health
# PURPOSE: Health check endpoint
# Dependencies: FastAPI
# CRITICAL: Include all service health indicators
# DO: Check database, Qdrant, and external services
# DONT: Expose sensitive configuration

from datetime import datetime, timezone

from fastapi import APIRouter

router = APIRouter()


@router.get("/health")
async def health_check() -> dict:
    return {
        "status": "healthy",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "service": "ai-corporate-docs-agent",
        "version": "1.0.0",
    }