import time
from typing import Dict, Any, Optional


class CacheManager:
    """Simple cache manager"""
    
    def __init__(self, max_size: int = 1000, ttl_seconds: int = 3600):
        """
        Initialize cache manager
        
        Args:
            max_size: Maximum cache entries
            ttl_seconds: Cache time-to-live (seconds)
        """
        self.cache: Dict[str, Dict[str, Any]] = {}
        self.max_size = max_size
        self.ttl_seconds = ttl_seconds
    
    def _generate_key(self, query: str, thread_id: Optional[str] = None) -> str:
        """
        Generate cache key
        
        Args:
            query: Query content
            thread_id: Thread ID (optional)
            
        Returns:
            str: Cache key
        """
        if thread_id:
            return f"{thread_id}:{query}"
        return query
    
    def get(self, query: str, thread_id: Optional[str] = None) -> Optional[Any]:
        """
        Get cache content
        
        Args:
            query: Query content
            thread_id: Thread ID (optional)
            
        Returns:
            Any: Cache content, returns None if miss
        """
        key = self._generate_key(query, thread_id)
        
        if key in self.cache:
            entry = self.cache[key]
            
            # Check if cache is expired
            if time.time() - entry["timestamp"] <= self.ttl_seconds:
                # Update access time
                entry["last_access"] = time.time()
                return entry["value"]
            
            # Expired, delete cache
            del self.cache[key]
        
        return None
    
    def set(self, query: str, value: Any, thread_id: Optional[str] = None, quality: float = 0.5) -> None:
        """
        Set cache content
        
        Args:
            query: Query content
            value: Cache value
            thread_id: Thread ID (optional)
            quality: Content quality score (0.0-1.0)
        """
        key = self._generate_key(query, thread_id)
        
        # Check if cache is full, if full then clean oldest or lowest scored entries
        if len(self.cache) >= self.max_size:
            self._evict_cache()
        
        # Add new cache
        self.cache[key] = {
            "value": value,
            "timestamp": time.time(),
            "last_access": time.time(),
            "quality": quality
        }
    
    def delete(self, query: str, thread_id: Optional[str] = None) -> bool:
        """
        Delete cache content
        
        Args:
            query: Query content
            thread_id: Thread ID (optional)
            
        Returns:
            bool: Whether deletion was successful
        """
        key = self._generate_key(query, thread_id)
        
        if key in self.cache:
            del self.cache[key]
            return True
        
        return False
    
    def update_quality(self, query: str, quality: float, thread_id: Optional[str] = None) -> bool:
        """
        Update cache content quality score
        
        Args:
            query: Query content
            quality: New quality score (0.0-1.0)
            thread_id: Thread ID (optional)
            
        Returns:
            bool: Whether update was successful
        """
        key = self._generate_key(query, thread_id)
        
        if key in self.cache:
            self.cache[key]["quality"] = max(0.0, min(1.0, quality))
            return True
        
        return False
    
    def clear(self) -> None:
        """Clear cache"""
        self.cache.clear()
    
    def _evict_cache(self) -> None:
        """Evict cache, remove oldest or lowest quality entries"""
        if not self.cache:
            return
        
        # Calculate priority based on last access time and quality score
        entries = [(k, v["last_access"], v["quality"]) for k, v in self.cache.items()]
        
        # Prioritize removing low quality, if quality is similar, remove oldest
        entries.sort(key=lambda x: (x[2], x[1]))
        
        # Remove lowest priority entry
        if entries:
            del self.cache[entries[0][0]]


# Create global instance
cache_manager = CacheManager()