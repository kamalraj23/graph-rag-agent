import os

from dotenv import load_dotenv

from graphrag_agent.config.settings import workers as core_workers

load_dotenv()


def _get_env_int(key: str, default: int) -> int:
    """Read integer environment variable, return default value if not set"""
    raw = os.getenv(key)
    if raw is None or raw == "":
        return default
    try:
        return int(raw)
    except ValueError as exc:
        raise ValueError(f"Environment variable {key} requires integer value, but actual value is {raw}") from exc


def _get_env_bool(key: str, default: bool) -> bool:
    """Read boolean environment variable, supports true/false/1/0 expressions"""
    raw = os.getenv(key)
    if raw is None or raw == "":
        return default
    return raw.lower() in {"1", "true", "y", "yes", "on"}


# ===== FastAPI / Uvicorn Runtime Parameters =====

SERVER_HOST = os.getenv("SERVER_HOST", "0.0.0.0")  # Service listening address
SERVER_PORT = _get_env_int("SERVER_PORT", 8000)  # Service port
SERVER_RELOAD = _get_env_bool("SERVER_RELOAD", False)  # Hot reload switch
SERVER_LOG_LEVEL = os.getenv("SERVER_LOG_LEVEL", "info")  # Log level

# Worker count prioritizes SERVER_WORKERS, otherwise falls back to core configuration
SERVER_WORKERS = _get_env_int("SERVER_WORKERS", core_workers) or core_workers

# Unified encapsulation of uvicorn.run available parameters
UVICORN_CONFIG = {
    "host": SERVER_HOST,
    "port": SERVER_PORT,
    "reload": SERVER_RELOAD,
    "log_level": SERVER_LOG_LEVEL,
    "workers": SERVER_WORKERS,
}
