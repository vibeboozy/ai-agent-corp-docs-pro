# ANCHOR: api.v1.router.api_router
# PURPOSE: Main API router combining all endpoints
# Dependencies: endpoints modules
# CRITICAL: Include all routers under /api/v1 prefix
# DO: Version API for future compatibility
# DONT: Expose internal paths

from fastapi import APIRouter

from app.api.v1.endpoints import conversations, documents, escalations, health, messages

api_router = APIRouter()

api_router.include_router(health.router, tags=["health"])
api_router.include_router(conversations.router, prefix="/conversations", tags=["conversations"])
api_router.include_router(messages.router, tags=["messages"])
api_router.include_router(documents.router, prefix="/documents", tags=["documents"])
api_router.include_router(escalations.router, prefix="/escalations", tags=["escalations"])