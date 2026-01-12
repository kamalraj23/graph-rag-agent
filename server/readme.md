# Knowledge Graph Q&A System Server

This module is a backend API implementation for an intelligent Q&A system based on knowledge graphs. The system manages knowledge graph data through Neo4j database and uses FastAPI to build web services, supporting chat Q&A, knowledge reasoning queries, graph visualization, and more.

## Project Structure

```
server/
├── main.py                   # FastAPI application entry file
├── models/                   # Data model definitions
│   ├── __init__.py
│   └── schemas.py            # Pydantic model definitions for request and response validation
├── routers/                  # API route definitions
│   ├── __init__.py           # Main router, includes sub-routers
│   ├── chat.py               # Chat-related API routes
│   ├── feedback.py           # User feedback API routes
│   ├── knowledge_graph.py    # Knowledge graph operation API routes
│   └── source.py             # Source content retrieval API routes
├── server_config/            # Server configuration
│   ├── __init__.py
│   └── database.py           # Database connection management
├── services/                 # Business logic services
│   ├── __init__.py
│   ├── agent_service.py      # Agent management service
│   ├── chat_service.py       # Chat processing service
│   └── kg_service.py         # Knowledge graph service
└── utils/                    # Utility functions
    ├── __init__.py
    ├── cache.py              # Cache management tools
    ├── concurrent.py         # Concurrency management tools
    ├── keywords.py           # Keyword extraction tools
    ├── neo4j_batch.py        # Neo4j batch processing tools
    └── performance.py        # Performance monitoring tools
```

## Core Implementation Concepts

### 1. FastAPI-Based Route Structure

The system adopts a modular design, dividing functionality into different route modules:
- `Chat`: Handles user Q&A interactions
- `Feedback`: Collects user feedback on answers
- `Knowledge Graph`: Provides graph query, operation, and reasoning functions
- `Source Content`: Retrieves original content of knowledge sources

### 2. Agent System Design

Unified management of multiple intelligent Agents through `AgentManager` class:
- `graph_agent`: Graph-based Q&A Agent
- `hybrid_agent`: Hybrid mode Agent
- `naive_rag_agent`: Basic retrieval augmented generation Agent
- `deep_research_agent`: Deep research Agent
- `fusion_agent`: Agent that fuses graph and RAG

The system can select appropriate Agents for processing based on different question types.

### 3. Knowledge Graph Service

Knowledge graph service (`kg_service.py`) provides rich graph operation functions:
- Graph query and visualization
- Extract knowledge graph data from message text
- Relationship reasoning between entities, including shortest path, common neighbors, path analysis
- Entity influence range analysis
- Community detection and analysis

### 4. Concurrency and Cache Management

The system implements efficient concurrency and cache management mechanisms:
- `ConcurrentManager`: Handles request locks and timeout cleanup
- `CacheManager`: Manages query result caching to improve response speed
- Supports session-level and global-level caching

### 5. Streaming Response Design

Supports streaming responses via Server-Sent Events (SSE):
- `chat_stream` interface can send incrementally updated text chunks
- Supports real-time display of execution traces in debug mode
- Provides separate display of thinking process and answer generation

## Core Functions and Features

### Chat Processing

- `process_chat`: Processes regular chat requests, supports multiple Agent types and debug mode
- `process_chat_stream`: Processes streaming chat requests, returns incremental text chunks
- `extract_iterations`: Extracts iteration round information from deep research process

### Knowledge Graph Related

- `extract_kg_from_message`: Extracts knowledge graph from Q&A results
- `get_knowledge_graph`: Gets graph data, supports query and filtering
- `get_shortest_path`: Queries shortest path between entities
- `get_entity_influence`: Analyzes entity influence range
- `get_simplified_community`: Implements community detection algorithm

### Agent Management

- `AgentManager.get_agent`: Gets Agent instance by type
- `AgentManager.clear_history`: Clears session history
- `format_execution_log`: Formats Agent execution logs

### Cache and Concurrency Processing

- `CacheManager.set/get`: Sets and gets cache content
- `ConcurrentManager.try_acquire_lock`: Attempts to acquire lock, prevents concurrency conflicts
- `measure_performance`: Performance measurement decorator, records API execution time

## Key Features

1. **Multi-Agent Collaboration**: Selects different Agents for processing based on question type
2. **Knowledge Graph Reasoning**: Supports multiple relationship reasoning algorithms and community detection
3. **Streaming Response**: Reduces first response time, provides better user experience
4. **Execution Trace Visualization**: Displays detailed reasoning process in debug mode
5. **Feedback Learning**: Improves answer quality and cache strategy through user feedback
