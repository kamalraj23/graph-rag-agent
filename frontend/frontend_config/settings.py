import os

from dotenv import load_dotenv

from graphrag_agent.config.settings import examples as eg

load_dotenv()


def _get_env_bool(key: str, default: bool) -> bool:
    """Read boolean environment variable"""
    raw = os.getenv(key)
    if raw is None or raw == "":
        return default
    return raw.lower() in {"1", "true", "yes", "y", "on"}


def _get_env_int(key: str, default: int) -> int:
    """Read integer environment variable"""
    raw = os.getenv(key)
    if raw is None or raw == "":
        return default
    try:
        return int(raw)
    except ValueError as exc:
        raise ValueError(f"Environment variable {key} requires integer value, but actual value is {raw}") from exc


# ===== Frontend Interface and Session Configuration =====

# Backend API URL - supports both root and versioned endpoints
_base_url = os.getenv("FRONTEND_API_URL", "http://localhost:8000")
API_URL = _base_url.rstrip("/")  # Remove trailing slash
API_VERSION = os.getenv("FRONTEND_API_VERSION", "v1")  # API version

# Full API URL with version prefix (for new endpoints)
API_URL_VERSIONED = f"{API_URL}/api/{API_VERSION}"

DEFAULT_AGENT_TYPE = os.getenv("FRONTEND_DEFAULT_AGENT", "naive_rag_agent")  # Default Agent
DEFAULT_DEBUG_MODE = _get_env_bool("FRONTEND_DEFAULT_DEBUG", False)  # Default whether to enable debug
DEFAULT_SHOW_THINKING = _get_env_bool("FRONTEND_SHOW_THINKING", True)  # Whether to display thinking process by default
DEFAULT_USE_DEEPER_TOOL = _get_env_bool("FRONTEND_USE_DEEPER_TOOL", True)  # Deep research tool default switch
DEFAULT_USE_STREAM = _get_env_bool("FRONTEND_USE_STREAM", True)  # Whether to use streaming output by default
DEFAULT_CHAIN_EXPLORATION = _get_env_bool("FRONTEND_USE_CHAIN_EXPLORATION", True)  # Chain exploration switch

# Example questions directly reuse core configuration to keep frontend and backend consistent
examples = eg

# ===== Knowledge Graph Display Parameters =====

KG_COLOR_PALETTE = [
    "#4285F4",  # Google Blue
    "#EA4335",  # Google Red
    "#FBBC05",  # Google Yellow
    "#34A853",  # Google Green
    "#7B1FA2",  # Purple
    "#0097A7",  # Cyan
    "#FF6D00",  # Orange
    "#757575",  # Gray
    "#607D8B",  # Blue Gray
    "#C2185B"   # Pink
]

NODE_TYPE_COLORS = {
    "Center": "#F0B2F4",     # Center/Source node - Purple
    "Source": "#4285F4",     # Source node - Blue
    "Target": "#EA4335",     # Target node - Red
    "Common": "#34A853",     # Common neighbors - Green
    "Level1": "#0097A7",     # Level 1 association - Cyan
    "Level2": "#FF6D00",     # Level 2 association - Orange
}

DEFAULT_KG_SETTINGS = {
    "physics_enabled": _get_env_bool("KG_PHYSICS_ENABLED", True),
    "node_size": _get_env_int("KG_NODE_SIZE", 25),
    "edge_width": _get_env_int("KG_EDGE_WIDTH", 2),
    "spring_length": _get_env_int("KG_SPRING_LENGTH", 150),
    "gravity": _get_env_int("KG_GRAVITY", -5000),
}
