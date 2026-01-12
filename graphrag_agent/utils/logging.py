"""
Centralized logging configuration for GraphRAG Agent.

Usage:
    from graphrag_agent.utils import get_logger
    logger = get_logger(__name__)
    logger.info("Message")
"""

import os
import sys
import logging
from typing import Optional
from pathlib import Path
from functools import lru_cache


# Global configuration
_LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()
_LOG_FORMAT = os.getenv(
    "LOG_FORMAT",
    "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
_LOG_FILE = os.getenv("LOG_FILE")

# Logger registry
_loggers: dict = {}


def setup_logging(
    level: Optional[str] = None,
    log_format: Optional[str] = None,
    log_file: Optional[str] = None,
    force: bool = False
) -> None:
    """
    Configure the root logging settings.
    
    Args:
        level: Log level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_format: Log message format string
        log_file: Path to log file (optional)
        force: Force reconfiguration even if already set up
    """
    global _LOG_LEVEL, _LOG_FORMAT, _LOG_FILE
    
    if level:
        _LOG_LEVEL = level.upper()
    if log_format:
        _LOG_FORMAT = log_format
    if log_file:
        _LOG_FILE = log_file
    
    # Get numeric log level
    numeric_level = getattr(logging, _LOG_LEVEL, logging.INFO)
    
    # Create handlers
    handlers = [logging.StreamHandler(sys.stdout)]
    
    if _LOG_FILE:
        # Ensure log directory exists
        log_path = Path(_LOG_FILE)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        handlers.append(logging.FileHandler(_LOG_FILE, encoding='utf-8'))
    
    # Configure root logger
    logging.basicConfig(
        level=numeric_level,
        format=_LOG_FORMAT,
        handlers=handlers,
        force=force
    )
    
    # Reduce noise from third-party libraries
    noisy_loggers = [
        "httpx", "httpcore", "neo4j", "urllib3",
        "asyncio", "langchain", "openai", "tiktoken"
    ]
    for logger_name in noisy_loggers:
        logging.getLogger(logger_name).setLevel(logging.WARNING)


def get_logger(name: str, level: Optional[str] = None) -> logging.Logger:
    """
    Get or create a logger with the given name.
    
    Args:
        name: Logger name (typically __name__)
        level: Optional override for log level
        
    Returns:
        Configured logger instance
    """
    if name in _loggers:
        return _loggers[name]
    
    # Ensure logging is set up
    if not logging.root.handlers:
        setup_logging()
    
    # Create logger
    logger = logging.getLogger(name)
    
    # Set level if specified
    if level:
        numeric_level = getattr(logging, level.upper(), None)
        if numeric_level:
            logger.setLevel(numeric_level)
    
    # Cache logger
    _loggers[name] = logger
    
    return logger


class LoggerMixin:
    """
    Mixin class to add logging capabilities to any class.
    
    Usage:
        class MyClass(LoggerMixin):
            def method(self):
                self.logger.info("Doing something")
    """
    
    @property
    @lru_cache(maxsize=None)
    def logger(self) -> logging.Logger:
        """Get logger for this class"""
        return get_logger(f"{self.__class__.__module__}.{self.__class__.__name__}")


# Performance logging helpers

class LogTimer:
    """
    Context manager for timing and logging operations.
    
    Usage:
        with LogTimer(logger, "Processing data"):
            # ... operation ...
    """
    
    def __init__(self, logger: logging.Logger, operation: str, level: int = logging.INFO):
        self.logger = logger
        self.operation = operation
        self.level = level
        self.start_time = None
    
    def __enter__(self):
        import time
        self.start_time = time.time()
        self.logger.log(self.level, f"Starting: {self.operation}")
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        import time
        elapsed = time.time() - self.start_time
        
        if exc_type:
            self.logger.error(f"Failed: {self.operation} ({elapsed:.3f}s) - {exc_val}")
        else:
            self.logger.log(self.level, f"Completed: {self.operation} ({elapsed:.3f}s)")
        
        return False  # Don't suppress exceptions


def log_function_call(logger: Optional[logging.Logger] = None, level: int = logging.DEBUG):
    """
    Decorator to log function calls and their duration.
    
    Usage:
        @log_function_call()
        def my_function(x, y):
            return x + y
    """
    def decorator(func):
        import functools
        import time
        
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            _logger = logger or get_logger(func.__module__)
            func_name = f"{func.__module__}.{func.__name__}"
            
            _logger.log(level, f"Calling {func_name}")
            start = time.time()
            
            try:
                result = func(*args, **kwargs)
                elapsed = time.time() - start
                _logger.log(level, f"Completed {func_name} ({elapsed:.3f}s)")
                return result
            except Exception as e:
                elapsed = time.time() - start
                _logger.error(f"Failed {func_name} ({elapsed:.3f}s): {e}")
                raise
        
        return wrapper
    return decorator

