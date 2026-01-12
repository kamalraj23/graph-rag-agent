from pydantic import BaseModel, Field, field_validator
from typing import Optional, List, Dict, Any
from graphrag_agent.config.settings import community_algorithm


# ===== Error Response Models =====

class ErrorDetail(BaseModel):
    """Error detail model"""
    field: Optional[str] = None
    message: str
    type: str


class ErrorResponse(BaseModel):
    """Standard error response model"""
    error: str
    message: str
    details: Optional[List[ErrorDetail]] = None
    timestamp: Optional[str] = None


# ===== Chat Models =====

class ChatRequest(BaseModel):
    """Chat request model"""
    message: str = Field(..., min_length=1, max_length=10000, description="User message")
    session_id: str = Field(..., min_length=1, max_length=128, pattern=r'^[a-zA-Z0-9_-]+$', description="Session identifier")
    debug: bool = Field(default=False, description="Enable debug mode")
    agent_type: str = Field(default="naive_rag_agent", description="Agent type to use")
    use_deeper_tool: Optional[bool] = Field(default=True, description="Use enhanced research tool")
    show_thinking: Optional[bool] = Field(default=False, description="Show reasoning process")
    
    @field_validator('agent_type')
    @classmethod
    def validate_agent_type(cls, v):
        valid_types = {'naive_rag_agent', 'graph_agent', 'hybrid_agent', 'deep_research_agent', 'fusion_agent'}
        if v not in valid_types:
            raise ValueError(f'Invalid agent_type. Must be one of: {", ".join(valid_types)}')
        return v


class ChatResponse(BaseModel):
    """Chat response model"""
    answer: str
    execution_log: Optional[List[Dict]] = None
    kg_data: Optional[Dict] = None
    reference: Optional[Dict] = None
    iterations: Optional[List[Dict]] = None


class SourceRequest(BaseModel):
    """Source content request model"""
    source_id: str


class SourceResponse(BaseModel):
    """Source content response model"""
    content: str


class SourceInfoResponse(BaseModel):
    """Source file information response model"""
    file_name: str


class ClearRequest(BaseModel):
    """Clear chat history request model"""
    session_id: str


class ClearResponse(BaseModel):
    """Clear chat history response model"""
    status: str
    remaining_messages: Optional[str] = None


class FeedbackRequest(BaseModel):
    """Feedback request model"""
    message_id: str
    query: str
    is_positive: bool
    thread_id: str
    agent_type: Optional[str] = "naive_rag_agent"


class FeedbackResponse(BaseModel):
    """Feedback response model"""
    status: str
    action: str

class SourceInfoBatchRequest(BaseModel):
    source_ids: List[str]

class ContentBatchRequest(BaseModel):
    chunk_ids: List[str]

class ReasoningRequest(BaseModel):
    reasoning_type: str
    entity_a: str
    entity_b: Optional[str] = None
    max_depth: Optional[int] = 3
    algorithm: Optional[str] = community_algorithm

class EntityData(BaseModel):
    id: str
    name: str
    type: str
    description: Optional[str] = ""
    properties: Optional[Dict[str, Any]] = {}

class EntityUpdateData(BaseModel):
    id: str
    name: Optional[str] = None
    type: Optional[str] = None
    description: Optional[str] = None
    properties: Optional[Dict[str, Any]] = None

class EntitySearchFilter(BaseModel):
    term: Optional[str] = None
    type: Optional[str] = None
    limit: Optional[int] = 100

class RelationData(BaseModel):
    source: str
    type: str
    target: str
    description: Optional[str] = ""
    weight: Optional[float] = 0.5
    properties: Optional[Dict[str, Any]] = {}

class RelationUpdateData(BaseModel):
    source: str
    original_type: str
    target: str
    new_type: Optional[str] = None
    description: Optional[str] = None
    weight: Optional[float] = None
    properties: Optional[Dict[str, Any]] = None

class RelationSearchFilter(BaseModel):
    source: Optional[str] = None
    target: Optional[str] = None
    type: Optional[str] = None
    limit: Optional[int] = 100

class EntityDeleteData(BaseModel):
    id: str

class RelationDeleteData(BaseModel):
    source: str
    type: str
    target: str