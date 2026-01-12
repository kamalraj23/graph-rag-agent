"""
GraphRAG Agent - Graph-based comprehensive RAG system

This package provides agents, search capabilities, graph processing, and caching mechanisms for advanced RAG applications.

Core usage flow:
1. Prepare documents (files/) - use pipelines.ingestion module
2. Build graph (full/incremental) - use integrations.build module
3. Search and Q&A - use search.tool or agents module
"""

__version__ = "0.1.0"

# ============ 1. Document Processing Module ============
from graphrag_agent.pipelines.ingestion import (
    DocumentProcessor,
    FileReader,
    ChineseTextChunker
)

# ============ 2. Graph Construction Module ============
# Core components
from graphrag_agent.graph import (
    GraphConnectionManager,
    connection_manager,
    EntityRelationExtractor,
    GraphWriter,
    GraphStructureBuilder
)

# Entity processing
from graphrag_agent.graph import (
    EntityMerger,
    SimilarEntityDetector,
    EntityDisambiguator,
    EntityAligner,
    EntityQualityProcessor
)

# Index management
from graphrag_agent.graph import (
    ChunkIndexManager,
    EntityIndexManager
)

# Community detection
from graphrag_agent.community import (
    CommunityDetectorFactory,
    CommunitySummarizerFactory
)

# ============ 3. Search Module ============
# Basic search
from graphrag_agent.search import (
    LocalSearch,
    GlobalSearch
)

# Search tools
from graphrag_agent.search import (
    LocalSearchTool,
    GlobalSearchTool,
    HybridSearchTool,
    NaiveSearchTool,
    DeepResearchTool
)

# ============ 4. Agent Module ============
# Note: Import specific Agent classes from graphrag_agent.agents when needed
# Example: from graphrag_agent.agents import FusionGraphRAGAgent

# ============ 5. Cache Management Module ============
from graphrag_agent.cache_manager import (
    CacheManager,
    # Storage backends
    MemoryCacheBackend,
    DiskCacheBackend,
    HybridCacheBackend,
    # Key strategies
    SimpleCacheKeyStrategy,
    ContextAwareCacheKeyStrategy,
    ContextAndKeywordAwareCacheKeyStrategy,
    # Vector similarity
    VectorSimilarityMatcher
)

# ============ 6. Evaluation Module ============
from graphrag_agent.evaluation.core import (
    BaseMetric,
    BaseEvaluator,
    AnswerEvaluationSample,
    AnswerEvaluationData,
    RetrievalEvaluationSample,
    RetrievalEvaluationData
)

from graphrag_agent.evaluation.evaluators import (
    AnswerEvaluator,
    GraphRAGRetrievalEvaluator,
    CompositeGraphRAGEvaluator
)

# ============ 7. Configuration Module ============
# Note: Configuration is typically set in graphrag_agent.config.settings
# Example: from graphrag_agent.config.settings import theme, entity_types

__all__ = [
    # Version
    '__version__',

    # Document processing
    'DocumentProcessor',
    'FileReader',
    'ChineseTextChunker',

    # Graph construction - core
    'GraphConnectionManager',
    'connection_manager',
    'EntityRelationExtractor',
    'GraphWriter',
    'GraphStructureBuilder',

    # Graph construction - entity processing
    'EntityMerger',
    'SimilarEntityDetector',
    'EntityDisambiguator',
    'EntityAligner',
    'EntityQualityProcessor',

    # Graph construction - indexing
    'ChunkIndexManager',
    'EntityIndexManager',

    # Community detection
    'CommunityDetectorFactory',
    'CommunitySummarizerFactory',

    # Search
    'LocalSearch',
    'GlobalSearch',
    'LocalSearchTool',
    'GlobalSearchTool',
    'HybridSearchTool',
    'NaiveSearchTool',
    'DeepResearchTool',

    # Cache
    'CacheManager',
    'MemoryCacheBackend',
    'DiskCacheBackend',
    'HybridCacheBackend',
    'SimpleCacheKeyStrategy',
    'ContextAwareCacheKeyStrategy',
    'ContextAndKeywordAwareCacheKeyStrategy',
    'VectorSimilarityMatcher',

    # Evaluation
    'BaseMetric',
    'BaseEvaluator',
    'AnswerEvaluationSample',
    'AnswerEvaluationData',
    'RetrievalEvaluationSample',
    'RetrievalEvaluationData',
    'AnswerEvaluator',
    'GraphRAGRetrievalEvaluator',
    'CompositeGraphRAGEvaluator',
]
