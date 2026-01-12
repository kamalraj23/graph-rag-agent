# Knowledge Graph Q&A System Frontend

This project is a frontend interface for an intelligent Q&A system based on knowledge graphs, built with Streamlit, providing a user-friendly interactive experience. The frontend works closely with the server, supporting multiple Agent types for Q&A modes, knowledge graph visualization, real-time streaming responses, and more.

## Project Structure

```
frontend/
├── app.py                          # Application entry file, initializes Streamlit app
├── components/                     # UI component modules
│   ├── __init__.py
│   ├── chat.py                     # Chat interface component
│   ├── debug.py                    # Debug panel component
│   ├── knowledge_graph/            # Knowledge graph related components
│   │   ├── __init__.py
│   │   ├── display.py              # Knowledge graph display component
│   │   ├── interaction.py          # Knowledge graph interaction script
│   │   ├── kg_styles.py            # Knowledge graph styles
│   │   ├── management.py           # Knowledge graph management component
│   │   └── visualization.py        # Knowledge graph visualization component
│   ├── sidebar.py                  # Sidebar component
│   └── styles.py                   # Global style definitions
├── frontend_config/                # Frontend configuration
│   ├── __init__.py
│   └── settings.py                 # Frontend settings file
└── utils/                          # Utility functions
    ├── __init__.py
    ├── api.py                      # API call functions
    ├── helpers.py                  # Helper functions
    ├── performance.py              # Performance monitoring tools
    └── state.py                    # Session state management
```

## Core Implementation Concepts

### 1. Multi-Mode User Interface

The system implements two main modes:
- **Standard Mode**: Focuses on the chat interface, providing a smooth Q&A experience
- **Debug Mode**: Adds a debug panel next to the chat interface, displaying execution traces, knowledge graphs, and source content

### 2. Agent Type Selection

Supports multiple Agent types, users can choose based on needs:
- `graph_agent`: Uses local and global search of knowledge graph
- `hybrid_agent`: Hybrid search approach
- `naive_rag_agent`: Traditional vector retrieval augmented generation
- `deep_research_agent`: Deep research Agent, supports multi-turn reasoning
- `fusion_agent`: Advanced Agent that fuses graph and RAG

### 3. Streaming Response Design

Implements streaming response functionality, able to display AI-generated content in real-time:
- Supports streaming display of regular answers
- Supports streaming display of thinking process (in deep_research_agent)
- Communicates with backend via SSE (Server-Sent Events) technology

### 4. Knowledge Graph Visualization

Uses interactive knowledge graph visualization:
- Uses pyvis to implement Neo4j-style graph interaction
- Supports double-click node focus, right-click menu operations
- Provides community detection and relationship reasoning functions

### 5. Session State Management

Uses Streamlit's session state (session_state) to manage application state:
- Maintains user session ID, message history
- Handles debug mode and caching
- Manages graph display settings and current view

## Core Functions and Features

### Chat Interface Management

- `display_chat_interface`: Renders main chat interface, handles message input and display
- `send_message`/`send_message_stream`: Sends messages to backend and processes responses
- `send_feedback`: Sends user feedback on answers

### Knowledge Graph Functions

- `visualize_knowledge_graph`: Visualizes knowledge graph data as interactive charts
- `display_knowledge_graph_tab`: Displays knowledge graph tab, including graph display and reasoning functions
- `get_kg_reasoning`: Gets reasoning results between entities

### Debug Functions

- `display_debug_panel`: Displays debug panel with multiple tabs
- `display_execution_trace_tab`: Displays execution traces, with specialized handling for different Agent types
- `display_formatted_logs`: Formats and displays iteration process of deep research Agent

### Session State Management

- `init_session_state`: Initializes session state variables, sets default values
- `clear_chat`: Clears chat history and related state, resets session

### Performance Monitoring

- `monitor_performance`: Performance monitoring decorator, tracks API call duration
- `display_performance_stats`: Displays performance statistics and charts
- `PerformanceCollector`: Class for collecting and analyzing performance data

## Key Features

1. **Multi-Mode Agent Selection**: Supports different types of Agents, adapting to different query scenarios
2. **Interactive Knowledge Graph**: Provides Neo4j-style graph interaction, supports node focus, community detection
3. **Deep Research Mode**: Supports thinking process visualization, displays AI's reasoning trajectory
4. **Streaming Response**: Real-time display of generated content, improves user experience
5. **Feedback Mechanism**: Allows users to provide feedback on answers, improves system quality
6. **Knowledge Graph Management**: Directly manage entities and relationships in UI
7. **Performance Monitoring**: Provides detailed API performance monitoring and analysis tools
