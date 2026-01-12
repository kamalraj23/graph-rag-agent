"""
Security configuration and middleware for the GraphRAG API server.
Includes API key authentication, rate limiting, and input validation.
"""

import os
import time
import hashlib
from typing import Optional, Dict, Callable
from collections import defaultdict
from functools import wraps

from fastapi import Request, HTTPException, Security, Depends
from fastapi.security import APIKeyHeader
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse


# ===== Configuration =====

def _get_env_int(key: str, default: int) -> int:
    """Get integer environment variable"""
    raw = os.getenv(key)
    if raw is None or raw == "":
        return default
    try:
        return int(raw)
    except ValueError:
        return default


def _get_env_list(key: str, default: str = "") -> list:
    """Get list from comma-separated environment variable"""
    raw = os.getenv(key, default)
    if not raw:
        return []
    return [item.strip() for item in raw.split(",") if item.strip()]


# Security settings
API_SECRET_KEY = os.getenv("API_SECRET_KEY", "")
RATE_LIMIT_PER_MINUTE = _get_env_int("RATE_LIMIT_PER_MINUTE", 60)
CORS_ORIGINS = _get_env_list("CORS_ORIGINS", "*")
MAX_REQUEST_SIZE = _get_env_int("MAX_REQUEST_SIZE", 10 * 1024 * 1024)  # 10MB default

# API Key header
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


# ===== Rate Limiting =====

class RateLimiter:
    """Simple in-memory rate limiter using sliding window"""
    
    def __init__(self, requests_per_minute: int = 60):
        self.requests_per_minute = requests_per_minute
        self.requests: Dict[str, list] = defaultdict(list)
        self.window_size = 60  # seconds
    
    def is_allowed(self, client_id: str) -> bool:
        """Check if request is allowed for given client"""
        if self.requests_per_minute <= 0:
            return True  # Rate limiting disabled
            
        current_time = time.time()
        window_start = current_time - self.window_size
        
        # Clean old requests
        self.requests[client_id] = [
            req_time for req_time in self.requests[client_id]
            if req_time > window_start
        ]
        
        # Check limit
        if len(self.requests[client_id]) >= self.requests_per_minute:
            return False
        
        # Record request
        self.requests[client_id].append(current_time)
        return True
    
    def get_remaining(self, client_id: str) -> int:
        """Get remaining requests for client"""
        if self.requests_per_minute <= 0:
            return -1  # Unlimited
            
        current_time = time.time()
        window_start = current_time - self.window_size
        
        # Count requests in window
        active_requests = len([
            req_time for req_time in self.requests[client_id]
            if req_time > window_start
        ])
        
        return max(0, self.requests_per_minute - active_requests)
    
    def cleanup(self):
        """Remove old entries to prevent memory leak"""
        current_time = time.time()
        window_start = current_time - self.window_size
        
        empty_clients = []
        for client_id, requests in self.requests.items():
            self.requests[client_id] = [
                req_time for req_time in requests
                if req_time > window_start
            ]
            if not self.requests[client_id]:
                empty_clients.append(client_id)
        
        for client_id in empty_clients:
            del self.requests[client_id]


# Global rate limiter instance
rate_limiter = RateLimiter(RATE_LIMIT_PER_MINUTE)


# ===== Middleware =====

class RateLimitMiddleware(BaseHTTPMiddleware):
    """Middleware for rate limiting requests"""
    
    async def dispatch(self, request: Request, call_next):
        # Skip rate limiting for health checks
        if request.url.path in ["/health", "/ready", "/metrics"]:
            return await call_next(request)
        
        # Get client identifier (IP or API key)
        client_id = self._get_client_id(request)
        
        if not rate_limiter.is_allowed(client_id):
            return JSONResponse(
                status_code=429,
                content={
                    "error": "Rate limit exceeded",
                    "message": f"Too many requests. Limit: {RATE_LIMIT_PER_MINUTE}/minute",
                    "retry_after": 60
                },
                headers={"Retry-After": "60"}
            )
        
        response = await call_next(request)
        
        # Add rate limit headers
        remaining = rate_limiter.get_remaining(client_id)
        if remaining >= 0:
            response.headers["X-RateLimit-Limit"] = str(RATE_LIMIT_PER_MINUTE)
            response.headers["X-RateLimit-Remaining"] = str(remaining)
        
        return response
    
    def _get_client_id(self, request: Request) -> str:
        """Get unique client identifier"""
        # Try API key first
        api_key = request.headers.get("X-API-Key")
        if api_key:
            return f"key:{hashlib.md5(api_key.encode()).hexdigest()[:16]}"
        
        # Fall back to IP
        forwarded = request.headers.get("X-Forwarded-For")
        if forwarded:
            return f"ip:{forwarded.split(',')[0].strip()}"
        
        client_host = request.client.host if request.client else "unknown"
        return f"ip:{client_host}"


class RequestValidationMiddleware(BaseHTTPMiddleware):
    """Middleware for request validation and security checks"""
    
    async def dispatch(self, request: Request, call_next):
        # Check content length
        content_length = request.headers.get("content-length")
        if content_length and int(content_length) > MAX_REQUEST_SIZE:
            return JSONResponse(
                status_code=413,
                content={
                    "error": "Request too large",
                    "message": f"Request size exceeds maximum of {MAX_REQUEST_SIZE} bytes"
                }
            )
        
        # Add security headers to response
        response = await call_next(request)
        
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        
        return response


# ===== Authentication Dependencies =====

async def verify_api_key(api_key: Optional[str] = Security(api_key_header)) -> Optional[str]:
    """
    Verify API key if authentication is enabled.
    Returns the API key if valid, None if auth is disabled.
    """
    # If no secret key configured, auth is disabled
    if not API_SECRET_KEY:
        return None
    
    # If auth is enabled, require valid key
    if not api_key:
        raise HTTPException(
            status_code=401,
            detail="API key required. Please provide X-API-Key header.",
            headers={"WWW-Authenticate": "ApiKey"}
        )
    
    if api_key != API_SECRET_KEY:
        raise HTTPException(
            status_code=403,
            detail="Invalid API key"
        )
    
    return api_key


def require_auth(func: Callable) -> Callable:
    """Decorator to require authentication on endpoints"""
    @wraps(func)
    async def wrapper(*args, api_key: str = Depends(verify_api_key), **kwargs):
        return await func(*args, **kwargs)
    return wrapper


# ===== Input Validation =====

def validate_message(message: str, max_length: int = 10000) -> str:
    """Validate and sanitize chat message input"""
    if not message or not message.strip():
        raise HTTPException(
            status_code=400,
            detail="Message cannot be empty"
        )
    
    message = message.strip()
    
    if len(message) > max_length:
        raise HTTPException(
            status_code=400,
            detail=f"Message too long. Maximum {max_length} characters."
        )
    
    return message


def validate_session_id(session_id: str) -> str:
    """Validate session ID format"""
    if not session_id:
        raise HTTPException(
            status_code=400,
            detail="Session ID required"
        )
    
    # Allow alphanumeric, hyphens, underscores
    import re
    if not re.match(r'^[a-zA-Z0-9_-]{1,128}$', session_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid session ID format. Use alphanumeric characters, hyphens, and underscores only (max 128 chars)."
        )
    
    return session_id


# ===== CORS Configuration =====

def get_cors_config() -> dict:
    """Get CORS configuration for FastAPI"""
    origins = CORS_ORIGINS if CORS_ORIGINS else ["*"]
    
    return {
        "allow_origins": origins,
        "allow_credentials": True,
        "allow_methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        "allow_headers": ["*"],
        "expose_headers": ["X-RateLimit-Limit", "X-RateLimit-Remaining"]
    }

