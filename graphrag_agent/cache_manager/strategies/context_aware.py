import hashlib
from .base import CacheKeyStrategy


class ContextAwareCacheKeyStrategy(CacheKeyStrategy):
    """Context-aware cache key strategy that considers conversation history"""
    
    def __init__(self, context_window: int = 3):
        """
        Initialize context-aware cache key strategy
        
        Args:
            context_window: Number of previous conversation history records to consider
        """
        self.context_window = context_window
        self.conversation_history = {}
        self.history_versions = {}
    
    def update_history(self, query: str, thread_id: str = "default", max_history: int = 10):
        """Update conversation history"""
        if thread_id not in self.conversation_history:
            self.conversation_history[thread_id] = []
            self.history_versions[thread_id] = 0
        
        # Add new query to history
        self.conversation_history[thread_id].append(query)
        
        # Keep history at manageable size
        if len(self.conversation_history[thread_id]) > max_history:
            self.conversation_history[thread_id] = self.conversation_history[thread_id][-max_history:]
        
        # Increment version number to ensure key changes when context changes
        self.history_versions[thread_id] += 1
    
    def generate_key(self, query: str, **kwargs) -> str:
        """Generate context-aware cache key"""
        thread_id = kwargs.get("thread_id", "default")
        
        # Get current session history
        history = self.conversation_history.get(thread_id, [])
        
        # Get history version number
        version = self.history_versions.get(thread_id, 0)
        
        # Build context string - includes the most recent n messages
        context = " ".join(history[-self.context_window:] if self.context_window > 0 else [])
        
        # Combine context, thread ID, version and query to generate cache key
        # Ensure thread ID is included in the key
        combined = f"thread:{thread_id}|ctx:{context}|v{version}|{query}".strip()
        return hashlib.md5(combined.encode('utf-8')).hexdigest()


class ContextAndKeywordAwareCacheKeyStrategy(CacheKeyStrategy):
    """Cache key strategy combining context and keywords, considering both conversation history and keywords"""
    
    def __init__(self, context_window: int = 3):
        """
        Initialize context and keyword-aware cache key strategy
        
        Args:
            context_window: Number of previous conversation history records to consider
        """
        self.context_window = context_window
        self.conversation_history = {}
        self.history_versions = {}
    
    def update_history(self, query: str, thread_id: str = "default", max_history: int = 10):
        """Update conversation history"""
        if thread_id not in self.conversation_history:
            self.conversation_history[thread_id] = []
            self.history_versions[thread_id] = 0
        
        # Add new query to history
        self.conversation_history[thread_id].append(query)
        
        # Keep history at manageable size
        if len(self.conversation_history[thread_id]) > max_history:
            self.conversation_history[thread_id] = self.conversation_history[thread_id][-max_history:]
        
        # Increment version number to ensure key changes when context changes
        self.history_versions[thread_id] += 1
    
    def generate_key(self, query: str, **kwargs) -> str:
        """Generate cache key considering both context and keywords"""
        thread_id = kwargs.get("thread_id", "default")
        key_parts = [f"thread:{thread_id}", query.strip()]
        
        # Add context information
        history = self.conversation_history.get(thread_id, [])
        version = self.history_versions.get(thread_id, 0)
        
        # Build context string - includes the most recent n messages
        if self.context_window > 0 and history:
            context = " ".join(history[-self.context_window:])
            key_parts.append(f"ctx:{hashlib.md5(context.encode('utf-8')).hexdigest()}")
        
        # Add version number
        key_parts.append(f"v:{version}")
        
        # Add low-level keywords
        low_level_keywords = kwargs.get("low_level_keywords", [])
        if low_level_keywords:
            key_parts.append("low:" + ",".join(sorted(low_level_keywords)))
        
        # Add high-level keywords
        high_level_keywords = kwargs.get("high_level_keywords", [])
        if high_level_keywords:
            key_parts.append("high:" + ",".join(sorted(high_level_keywords)))
        
        # Generate final key
        key_str = "||".join(key_parts)
        return hashlib.md5(key_str.encode('utf-8')).hexdigest()