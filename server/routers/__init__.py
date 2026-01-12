from fastapi import APIRouter
from . import chat, feedback, knowledge_graph, source

# Create main router
api_router = APIRouter()

# Include sub-routers with prefixes for better organization
api_router.include_router(chat.router, tags=["Chat"])
api_router.include_router(feedback.router, tags=["Feedback"])
api_router.include_router(knowledge_graph.router, prefix="/kg", tags=["Knowledge Graph"])
api_router.include_router(source.router, tags=["Source Content"])

__all__ = ['api_router']