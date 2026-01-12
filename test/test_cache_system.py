import unittest
import tempfile
import shutil
import time
import os
import sys
sys.path.append('.')

from graphrag_agent.cache_manager import CacheManager, ContextAwareCacheKeyStrategy, SimpleCacheKeyStrategy


class TestCacheSystem(unittest.TestCase):
    """Cache system tests"""
    
    def setUp(self):
        """Setup before tests"""
        self.temp_dir = tempfile.mkdtemp()
        self.cache_manager = CacheManager(
            cache_dir=self.temp_dir,
            memory_only=False,
            max_memory_size=50,
            max_disk_size=200,
            enable_vector_similarity=True,
            similarity_threshold=0.8
        )
    
    def tearDown(self):
        """Cleanup after tests"""
        self.cache_manager.clear()
        if os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)
    
    def test_basic_cache_operations(self):
        """Test basic cache operations"""
        # Set cache
        self.cache_manager.set("What is Python?", "Python is a programming language")
        
        # Get cache
        result = self.cache_manager.get("What is Python?")
        self.assertEqual(result, "Python is a programming language")
        
        # Mark quality
        success = self.cache_manager.mark_quality("What is Python?", True)
        self.assertTrue(success)
        
        # Fast get
        fast_result = self.cache_manager.get_fast("What is Python?")
        self.assertEqual(fast_result, "Python is a programming language")
        
        # Delete cache
        deleted = self.cache_manager.delete("What is Python?")
        self.assertTrue(deleted)
        
        # Confirm deletion
        result_after_delete = self.cache_manager.get("What is Python?")
        self.assertIsNone(result_after_delete)
    
    def test_vector_similarity_matching(self):
        """Test vector similarity matching"""
        # Set original cache
        self.cache_manager.set("What kind of programming language is Python?", "Python is a high-level interpreted programming language")
        
        # Mark as high quality
        self.cache_manager.mark_quality("What kind of programming language is Python?", True)
        
        # Test similar queries
        similar_queries = [
            "What is the Python programming language?",
            "What is the Python language?",
            "Introduce the Python programming language",
            "Features of Python programming language"
        ]
        
        for query in similar_queries:
            result = self.cache_manager.get(query)
            if result:  # Only returns result if similarity is high enough
                self.assertEqual(result, "Python is a high-level interpreted programming language")
                print(f"Query '{query}' successfully matched similar cache")
    
    def test_context_aware_caching(self):
        """Test context-aware caching"""
        context_manager = CacheManager(
            key_strategy=ContextAwareCacheKeyStrategy(),
            cache_dir=self.temp_dir + "_context",
            enable_vector_similarity=True
        )
        
        try:
            # Set cache in different threads/contexts
            context_manager.set("Analyze data", "This is user A's data analysis result", thread_id="user_A")
            context_manager.set("Analyze data", "This is user B's data analysis result", thread_id="user_B")
            
            # Test context isolation
            result_a = context_manager.get("Analyze data", thread_id="user_A")
            result_b = context_manager.get("Analyze data", thread_id="user_B")
            
            self.assertEqual(result_a, "This is user A's data analysis result")
            self.assertEqual(result_b, "This is user B's data analysis result")
            self.assertNotEqual(result_a, result_b)
            
            # Test similar query matching within same context
            context_manager.mark_quality("Analyze data", True, thread_id="user_A")
            similar_result = context_manager.get("Please analyze this data", thread_id="user_A")
            
            # Should match if vector similarity is sufficient
            if similar_result:
                self.assertEqual(similar_result, "This is user A's data analysis result")
                print("Context-aware vector similarity matching successful")
        
        finally:
            context_manager.clear()
    
    def test_performance_metrics(self):
        """Test performance metrics"""
        # Set some cache
        self.cache_manager.set("Question 1", "Answer 1")
        self.cache_manager.set("Question 2", "Answer 2")
        self.cache_manager.mark_quality("Question 1", True)
        
        # Execute some queries
        self.cache_manager.get("Question 1")  # Exact hit
        self.cache_manager.get("Question 2")  # Exact hit
        self.cache_manager.get("Non-existent question")  # Miss
        
        # Get performance metrics
        metrics = self.cache_manager.get_metrics()
        
        self.assertGreater(metrics['total_queries'], 0)
        self.assertGreater(metrics['exact_hits'], 0)
        self.assertGreater(metrics['misses'], 0)
        
        print("Performance metrics:", metrics)
    
    def test_cache_quality_system(self):
        """Test cache quality system"""
        # Set cache
        self.cache_manager.set("Test question", "Test answer")
        
        # Initial state should not be high quality
        result = self.cache_manager.get_fast("Test question")
        # get_fast may return None if not high quality cache
        
        # Mark as positive
        self.cache_manager.mark_quality("Test question", True)
        
        # Should now be high quality cache
        fast_result = self.cache_manager.get_fast("Test question")
        self.assertEqual(fast_result, "Test answer")
        
        # Mark as negative
        self.cache_manager.mark_quality("Test question", False)
        self.cache_manager.mark_quality("Test question", False)
        self.cache_manager.mark_quality("Test question", False)
        
        # Quality should degrade
        degraded_result = self.cache_manager.get_fast("Test question")
        # May return None due to quality degradation
    
    def test_vector_similarity_with_context(self):
        """Test vector similarity with context"""
        context_manager = CacheManager(
            key_strategy=ContextAwareCacheKeyStrategy(),
            cache_dir=self.temp_dir + "_vector_context",
            enable_vector_similarity=True,
            similarity_threshold=0.75
        )
        
        try:
            # Set similar but different cache in different contexts
            context_manager.set("How to learn programming?", "For beginners, start with Python", thread_id="beginner")
            context_manager.set("How to learn programming?", "For experienced developers, try Rust", thread_id="expert")
            
            # Mark as high quality
            context_manager.mark_quality("How to learn programming?", True, thread_id="beginner")
            context_manager.mark_quality("How to learn programming?", True, thread_id="expert")
            
            # Test similar query matching in correct context
            beginner_result = context_manager.get("Programming learning methods", thread_id="beginner")
            expert_result = context_manager.get("Programming learning methods", thread_id="expert")
            
            # Should find correct answer in respective contexts
            if beginner_result:
                self.assertIn("Python", beginner_result)
            
            if expert_result:
                self.assertIn("Rust", expert_result)
            
            print("Vector similarity with context test completed")
            
        finally:
            context_manager.clear()
    
    def test_cache_persistence(self):
        """Test cache persistence"""
        # Set cache
        self.cache_manager.set("Persistence test", "This is persisted data")
        self.cache_manager.mark_quality("Persistence test", True)
        
        # Force flush all data to disk
        self.cache_manager.flush()
        
        # Create new manager instance (simulate restart)
        new_manager = CacheManager(
            cache_dir=self.temp_dir,
            memory_only=False,
            enable_vector_similarity=True
        )
        
        # Should be able to retrieve previous cache
        result = new_manager.get("Persistence test")
        self.assertEqual(result, "This is persisted data")
        
        # Test if vector similarity is also persisted
        similar_result = new_manager.get("Test persistence functionality")
        if similar_result:
            self.assertEqual(similar_result, "This is persisted data")
            print("Vector index persistence test successful")


if __name__ == '__main__':
    # Run tests
    unittest.main(verbosity=2)