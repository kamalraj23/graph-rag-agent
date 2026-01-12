"""
Health check and status endpoints for the GraphRAG API server.
Provides endpoints for monitoring, readiness probes, and system status.
"""

import os
import time
import psutil
from typing import Dict, Any
from datetime import datetime

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from server_config.database import get_db_manager


# ===== Response Models =====

class HealthResponse(BaseModel):
    """Health check response"""
    status: str
    timestamp: str
    version: str = "1.0.0"


class ReadinessResponse(BaseModel):
    """Readiness check response"""
    status: str
    checks: Dict[str, Any]
    timestamp: str


class StatusResponse(BaseModel):
    """Detailed system status response"""
    status: str
    uptime_seconds: float
    version: str
    environment: str
    components: Dict[str, Any]
    resources: Dict[str, Any]
    timestamp: str


# ===== Router =====

router = APIRouter(prefix="/api/v1", tags=["Health"])

# Track server start time
_start_time = time.time()


@router.get("/health", response_model=HealthResponse)
async def health_check():
    """
    Basic health check endpoint.
    Returns 200 if the server is running.
    Used for basic liveness probes.
    """
    return HealthResponse(
        status="healthy",
        timestamp=datetime.utcnow().isoformat()
    )


@router.get("/ready", response_model=ReadinessResponse)
async def readiness_check():
    """
    Readiness check endpoint.
    Verifies all required services are available.
    Used for Kubernetes readiness probes.
    """
    checks = {}
    overall_status = "ready"
    
    # Check Neo4j connection
    try:
        db_manager = get_db_manager()
        if db_manager and db_manager.driver:
            with db_manager.driver.session() as session:
                session.run("RETURN 1")
            checks["neo4j"] = {"status": "connected", "healthy": True}
        else:
            checks["neo4j"] = {"status": "not_configured", "healthy": False}
            overall_status = "not_ready"
    except Exception as e:
        checks["neo4j"] = {"status": "error", "error": str(e), "healthy": False}
        overall_status = "not_ready"
    
    # Check LLM configuration
    llm_api_key = os.getenv("OPENAI_API_KEY", "")
    if llm_api_key:
        checks["llm"] = {"status": "configured", "healthy": True}
    else:
        checks["llm"] = {"status": "not_configured", "healthy": False}
        overall_status = "not_ready"
    
    # Check cache directory
    cache_dir = os.getenv("CACHE_DIR", "./cache")
    try:
        os.makedirs(cache_dir, exist_ok=True)
        checks["cache"] = {"status": "available", "path": cache_dir, "healthy": True}
    except Exception as e:
        checks["cache"] = {"status": "error", "error": str(e), "healthy": False}
    
    return ReadinessResponse(
        status=overall_status,
        checks=checks,
        timestamp=datetime.utcnow().isoformat()
    )


@router.get("/status", response_model=StatusResponse)
async def system_status():
    """
    Detailed system status endpoint.
    Returns comprehensive information about system health and resources.
    """
    # Calculate uptime
    uptime = time.time() - _start_time
    
    # Get environment
    environment = os.getenv("ENVIRONMENT", "development")
    
    # Component status
    components = {}
    
    # Neo4j status
    try:
        db_manager = get_db_manager()
        if db_manager and db_manager.driver:
            with db_manager.driver.session() as session:
                result = session.run("CALL dbms.components() YIELD name, versions RETURN name, versions")
                record = result.single()
                if record:
                    components["neo4j"] = {
                        "status": "connected",
                        "name": record["name"],
                        "version": record["versions"][0] if record["versions"] else "unknown"
                    }
                else:
                    components["neo4j"] = {"status": "connected", "version": "unknown"}
        else:
            components["neo4j"] = {"status": "not_configured"}
    except Exception as e:
        components["neo4j"] = {"status": "error", "error": str(e)}
    
    # LLM configuration
    llm_model = os.getenv("OPENAI_LLM_MODEL", "not_configured")
    embedding_model = os.getenv("OPENAI_EMBEDDINGS_MODEL", "not_configured")
    components["llm"] = {
        "model": llm_model,
        "embedding_model": embedding_model,
        "base_url": os.getenv("OPENAI_BASE_URL", "default")[:50] + "..."  # Truncate for security
    }
    
    # Agent status
    try:
        from services.agent_service import agent_manager
        components["agents"] = {
            "available_types": list(agent_manager.agent_classes.keys()),
            "active_instances": len(agent_manager.agent_instances)
        }
    except Exception as e:
        components["agents"] = {"status": "error", "error": str(e)}
    
    # System resources
    resources = {}
    try:
        # CPU
        resources["cpu"] = {
            "percent": psutil.cpu_percent(interval=0.1),
            "count": psutil.cpu_count()
        }
        
        # Memory
        memory = psutil.virtual_memory()
        resources["memory"] = {
            "total_gb": round(memory.total / (1024**3), 2),
            "available_gb": round(memory.available / (1024**3), 2),
            "percent_used": memory.percent
        }
        
        # Disk
        disk = psutil.disk_usage("/")
        resources["disk"] = {
            "total_gb": round(disk.total / (1024**3), 2),
            "free_gb": round(disk.free / (1024**3), 2),
            "percent_used": disk.percent
        }
    except Exception as e:
        resources["error"] = str(e)
    
    # Overall status
    overall_status = "healthy"
    if components.get("neo4j", {}).get("status") == "error":
        overall_status = "degraded"
    
    return StatusResponse(
        status=overall_status,
        uptime_seconds=round(uptime, 2),
        version="1.0.0",
        environment=environment,
        components=components,
        resources=resources,
        timestamp=datetime.utcnow().isoformat()
    )


@router.get("/metrics")
async def metrics():
    """
    Basic metrics endpoint for monitoring.
    Returns Prometheus-compatible metrics.
    """
    uptime = time.time() - _start_time
    
    # Get resource metrics
    cpu_percent = psutil.cpu_percent(interval=0.1)
    memory = psutil.virtual_memory()
    
    # Get agent metrics
    try:
        from services.agent_service import agent_manager
        active_agents = len(agent_manager.agent_instances)
    except:
        active_agents = 0
    
    # Format as Prometheus metrics
    metrics_output = f"""# HELP graphrag_uptime_seconds Server uptime in seconds
# TYPE graphrag_uptime_seconds gauge
graphrag_uptime_seconds {uptime:.2f}

# HELP graphrag_cpu_percent CPU usage percentage
# TYPE graphrag_cpu_percent gauge
graphrag_cpu_percent {cpu_percent}

# HELP graphrag_memory_percent Memory usage percentage
# TYPE graphrag_memory_percent gauge
graphrag_memory_percent {memory.percent}

# HELP graphrag_active_agents Number of active agent instances
# TYPE graphrag_active_agents gauge
graphrag_active_agents {active_agents}
"""
    
    from fastapi.responses import PlainTextResponse
    return PlainTextResponse(content=metrics_output, media_type="text/plain")

