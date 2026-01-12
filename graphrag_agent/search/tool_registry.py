"""
Search tool registry

Centralized listing of LangChain-callable search classes for unified reference across multi-agent layers.
"""

from typing import Any, Dict, Type

from graphrag_agent.search.tool.base import BaseSearchTool
from graphrag_agent.search.tool.local_search_tool import LocalSearchTool
from graphrag_agent.search.tool.global_search_tool import GlobalSearchTool
from graphrag_agent.search.tool.hybrid_tool import HybridSearchTool
from graphrag_agent.search.tool.naive_search_tool import NaiveSearchTool
from graphrag_agent.search.tool.deep_research_tool import DeepResearchTool
from graphrag_agent.search.tool.deeper_research_tool import DeeperResearchTool
from graphrag_agent.search.tool.chain_exploration_tool import ChainOfExplorationTool
from graphrag_agent.search.tool.hypothesis_tool import HypothesisGeneratorTool
from graphrag_agent.search.tool.validation_tool import AnswerValidationTool

TOOL_REGISTRY: Dict[str, Type[BaseSearchTool]] = {
    "local_search": LocalSearchTool,
    "global_search": GlobalSearchTool,
    "hybrid_search": HybridSearchTool,
    "naive_search": NaiveSearchTool,
    "deep_research": DeepResearchTool,
    "deeper_research": DeeperResearchTool,
}

# Extra exposed specialized tools (not inheriting from BaseSearchTool)
EXTRA_TOOL_FACTORIES: Dict[str, Any] = {
    "chain_exploration": ChainOfExplorationTool,
    "hypothesis_generator": HypothesisGeneratorTool,
    "answer_validator": AnswerValidationTool,
}


def get_tool_class(tool_name: str) -> Type[BaseSearchTool]:
    """Get tool class by name, raises KeyError if not found"""
    return TOOL_REGISTRY[tool_name]


def available_tools() -> Dict[str, Type[BaseSearchTool]]:
    """Return a shallow copy of the registry"""
    return dict(TOOL_REGISTRY)


def available_extra_tools() -> Dict[str, Any]:
    """Return a shallow copy of extra tool factories"""
    return dict(EXTRA_TOOL_FACTORIES)


def create_extra_tool(tool_name: str) -> Any:
    """Create an extra tool instance by name."""
    factory = EXTRA_TOOL_FACTORIES[tool_name]
    return factory()


__all__ = [
    "TOOL_REGISTRY",
    "EXTRA_TOOL_FACTORIES",
    "get_tool_class",
    "available_tools",
    "available_extra_tools",
    "create_extra_tool",
]
