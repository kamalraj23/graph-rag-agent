"""
GraphRAG Agent API Server

A production-ready FastAPI server for the GraphRAG knowledge graph Q&A system.
Includes health checks, security middleware, CORS, rate limiting, and proper logging.
"""

import os
import sys
import logging
from contextlib import asynccontextmanager
from datetime import datetime

import uvicorn
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from routers import api_router
from routers.health import router as health_router
from server_config.database import get_db_manager
from server_config.settings import UVICORN_CONFIG
from server_config.security import (
    RateLimitMiddleware,
    RequestValidationMiddleware,
    get_cors_config,
    rate_limiter
)
from services.agent_service import agent_manager


# ===== Logging Configuration =====

def setup_logging():
    """Configure logging for the server"""
    log_level = os.getenv("LOG_LEVEL", "INFO").upper()
    log_format = os.getenv(
        "LOG_FORMAT",
        "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )
    
    # Create logs directory if needed
    log_file = os.getenv("LOG_FILE")
    if log_file:
        os.makedirs(os.path.dirname(log_file), exist_ok=True)
    
    # Configure root logger
    logging.basicConfig(
        level=getattr(logging, log_level, logging.INFO),
        format=log_format,
        handlers=[
            logging.StreamHandler(sys.stdout),
            *([logging.FileHandler(log_file)] if log_file else [])
        ]
    )
    
    # Reduce noise from third-party libraries
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    logging.getLogger("neo4j").setLevel(logging.WARNING)
    
    return logging.getLogger("graphrag")


logger = setup_logging()


# ===== Lifespan Management =====

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Manage application lifecycle.
    Handles startup and shutdown events.
    """
    # Startup
    logger.info("=" * 50)
    logger.info("Starting GraphRAG Agent Server")
    logger.info("=" * 50)
    
    # Verify database connection
    try:
        db_manager = get_db_manager()
        if db_manager and db_manager.driver:
            logger.info("Neo4j connection established")
        else:
            logger.warning("Neo4j not configured - some features may be unavailable")
    except Exception as e:
        logger.error(f"Failed to connect to Neo4j: {e}")
    
    # Log configuration
    logger.info(f"Server port: {UVICORN_CONFIG.get('port', 8000)}")
    logger.info(f"Workers: {UVICORN_CONFIG.get('workers', 1)}")
    logger.info(f"Environment: {os.getenv('ENVIRONMENT', 'development')}")
    
    logger.info("Server startup complete")
    
    yield  # Server is running
    
    # Shutdown
    logger.info("Shutting down GraphRAG Agent Server...")
    
    # Close all Agent resources
    try:
        agent_manager.close_all()
        logger.info("Agent resources cleaned up")
    except Exception as e:
        logger.error(f"Error closing agents: {e}")
    
    # Close Neo4j connection
    try:
        db_manager = get_db_manager()
        if db_manager and db_manager.driver:
            db_manager.driver.close()
            logger.info("Neo4j connection closed")
    except Exception as e:
        logger.error(f"Error closing Neo4j connection: {e}")
    
    # Cleanup rate limiter
    rate_limiter.cleanup()
    
    logger.info("Server shutdown complete")


# ===== Application Factory =====

def create_app() -> FastAPI:
    """Create and configure the FastAPI application"""
    
    app = FastAPI(
        title="GraphRAG Agent API",
        description="""
# GraphRAG Knowledge Graph Q&A System API

An intelligent Q&A system that combines knowledge graphs with retrieval-augmented generation (RAG).

## Features

- **Multiple Agent Types**: NaiveRAG, GraphAgent, HybridAgent, DeepResearchAgent, FusionAgent
- **Knowledge Graph**: Neo4j-based knowledge storage and retrieval
- **Deep Search**: Multi-step reasoning with evidence tracking
- **Streaming Responses**: Real-time answer generation

## Authentication

If API_SECRET_KEY is configured, include `X-API-Key` header in all requests.

## Rate Limiting

Requests are rate-limited per IP/API key. Check response headers:
- `X-RateLimit-Limit`: Maximum requests per minute
- `X-RateLimit-Remaining`: Remaining requests in current window
        """,
        version="1.0.0",
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan
    )
    
    # Add CORS middleware
    cors_config = get_cors_config()
    app.add_middleware(
        CORSMiddleware,
        **cors_config
    )
    
    # Add custom middleware
    app.add_middleware(RequestValidationMiddleware)
    app.add_middleware(RateLimitMiddleware)
    
    # Add routers
    app.include_router(health_router)  # Health checks at /api/v1/
    app.include_router(api_router, prefix="/api/v1")  # Main API at /api/v1/
    
    # Legacy routes (backward compatibility)
    app.include_router(api_router)  # Also mount at root for existing clients
    
    # Add exception handlers
    register_exception_handlers(app)
    
    return app


def register_exception_handlers(app: FastAPI):
    """Register custom exception handlers"""
    
    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(request: Request, exc: RequestValidationError):
        """Handle request validation errors"""
        errors = []
        for error in exc.errors():
            errors.append({
                "field": ".".join(str(loc) for loc in error["loc"]),
                "message": error["msg"],
                "type": error["type"]
            })
        
        return JSONResponse(
            status_code=422,
            content={
                "error": "Validation Error",
                "message": "Invalid request data",
                "details": errors,
                "timestamp": datetime.utcnow().isoformat()
            }
        )
    
    @app.exception_handler(Exception)
    async def general_exception_handler(request: Request, exc: Exception):
        """Handle unexpected exceptions"""
        logger.exception(f"Unhandled exception: {exc}")
        
        # Don't expose internal errors in production
        environment = os.getenv("ENVIRONMENT", "development")
        if environment == "production":
            detail = "An internal error occurred"
        else:
            detail = str(exc)
        
        return JSONResponse(
            status_code=500,
            content={
                "error": "Internal Server Error",
                "message": detail,
                "timestamp": datetime.utcnow().isoformat()
            }
        )


# Create the application
app = create_app()


# ===== Root Endpoints =====

@app.get("/", tags=["Root"])
async def root():
    """Root endpoint - API information"""
    return {
        "name": "GraphRAG Agent API",
        "version": "1.0.0",
        "description": "Knowledge Graph Q&A System with RAG",
        "docs": "/docs",
        "health": "/api/v1/health",
        "status": "/api/v1/status"
    }


@app.get("/ping", tags=["Root"])
async def ping():
    """Simple ping endpoint for basic connectivity check"""
    return {"status": "pong", "timestamp": datetime.utcnow().isoformat()}


# ===== Entry Point =====

if __name__ == "__main__":
    # Get configuration
    host = UVICORN_CONFIG.get("host", "0.0.0.0")
    port = UVICORN_CONFIG.get("port", 8000)
    reload = UVICORN_CONFIG.get("reload", False)
    log_level = UVICORN_CONFIG.get("log_level", "info")
    workers = UVICORN_CONFIG.get("workers", 1)
    
    logger.info(f"Starting server on {host}:{port}")
    
    # Run with uvicorn
    uvicorn.run(
        "main:app",
        host=host,
        port=port,
        reload=reload,
        log_level=log_level,
        workers=workers if not reload else 1  # Can't use workers with reload
    )
