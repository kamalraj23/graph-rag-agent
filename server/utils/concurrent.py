import threading
import time
from typing import Dict


class ConcurrentManager:
    """Concurrency manager for handling request locks and timeout cleanup"""
    
    def __init__(self, timeout_seconds=300, lock_wait_timeout=10):
        """
        Initialize concurrency manager
        
        Args:
            timeout_seconds: Lock timeout (seconds)
            lock_wait_timeout: Maximum wait time when acquiring lock (seconds)
        """
        self.locks: Dict[str, threading.Lock] = {}
        self.timestamps: Dict[str, float] = {}
        self.timeout_seconds = timeout_seconds
        self.lock_wait_timeout = lock_wait_timeout
    
    def get_lock(self, key: str) -> threading.Lock:
        """
        Get lock for specified key
        
        Args:
            key: Lock key name
            
        Returns:
            threading.Lock: Thread lock object
        """
        if key not in self.locks:
            self.locks[key] = threading.Lock()
            self.timestamps[key] = time.time()
        return self.locks[key]
    
    def update_timestamp(self, key: str) -> None:
        """
        Update timestamp for specified key
        
        Args:
            key: Lock key name
        """
        self.timestamps[key] = time.time()
    
    def try_acquire_lock(self, key: str, wait: bool = False) -> bool:
        """
        Try to acquire lock, can optionally wait for a period
        
        Args:
            key: Lock key name
            wait: Whether to wait for lock release
            
        Returns:
            bool: Whether lock was successfully acquired
        """
        lock = self.get_lock(key)
        if wait:
            # Wait mode, wait at most lock_wait_timeout seconds
            return lock.acquire(blocking=True, timeout=self.lock_wait_timeout)
        else:
            # Non-wait mode, return result immediately
            return lock.acquire(blocking=False)
    
    def release_lock(self, key: str) -> None:
        """
        Release lock for specified key
        
        Args:
            key: Lock key name
        """
        if key in self.locks and self.locks[key].locked():
            self.locks[key].release()
    
    def cleanup_expired_locks(self) -> None:
        """Clean up expired locks"""
        current_time = time.time()
        expired_keys = []
        
        for key, timestamp in self.timestamps.items():
            if current_time - timestamp > self.timeout_seconds:
                expired_keys.append(key)
        
        for key in expired_keys:
            if key in self.locks:
                try:
                    if self.locks[key].locked():
                        # Force release long-held locks
                        self.locks[key].release()
                    del self.locks[key]
                except:
                    pass  # Ignore errors when deleting locks
            if key in self.timestamps:
                del self.timestamps[key]


# Create global instances
chat_manager = ConcurrentManager()
feedback_manager = ConcurrentManager()