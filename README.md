# GraphRAG Agent

<div align="center">

**A Production-Ready Knowledge Graph-Enhanced RAG System with Multi-Agent Collaboration**

[![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-green.svg)](https://fastapi.tiangolo.com/)
[![Neo4j](https://img.shields.io/badge/Neo4j-5.22+-orange.svg)](https://neo4j.com/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

[Features](#-features) • [Quick Start](#-quick-start) • [Documentation](#-documentation) • [API Reference](#-api-reference) • [Contributing](#-contributing)

</div>

---

## 📋 Overview

**GraphRAG Agent** is a production-ready intelligent Q&A system that combines **GraphRAG** (Graph-based Retrieval-Augmented Generation) with **DeepSearch** capabilities. It leverages knowledge graphs to provide explainable, reasoning-capable answers with multi-agent collaboration.

### Key Highlights

- 🎯 **Graph-Enhanced RAG**: Knowledge graphs provide structured context for better retrieval
- 🤖 **Multi-Agent System**: Plan-Execute-Report architecture for complex queries
- 🔍 **DeepSearch Integration**: Multi-step reasoning with evidence tracking
- 🏗️ **Production-Ready**: Security, monitoring, health checks, and Docker support
- 📊 **Explainable AI**: Visual reasoning traces and knowledge graph exploration
- 🔄 **Incremental Updates**: Dynamic knowledge graph updates without full rebuild

---

## ✨ Features

### Core Capabilities

- **Multiple Agent Types**
  - `NaiveRagAgent`: Simple vector retrieval for quick answers
  - `GraphAgent`: Graph-based reasoning with relationship traversal
  - `HybridAgent`: Combines multiple retrieval strategies
  - `DeepResearchAgent`: Multi-step think-search-reasoning
  - `FusionGraphRAGAgent`: Advanced Plan-Execute-Report multi-agent system

- **Knowledge Graph Construction**
  - LLM-driven entity and relationship extraction
  - Entity disambiguation and alignment
  - Community detection (Leiden/SLLPA algorithms)
  - Incremental updates with conflict resolution
  - Multi-format document support (PDF, DOCX, TXT, MD, CSV, JSON, YAML)

- **Advanced Search**
  - Local search: Entity-centric neighborhood exploration
  - Global search: Community-level summarization
  - Hybrid search: Multi-hop graph traversal
  - Deep research: Evidence chain tracking
  - Chain of exploration: Multi-step reasoning paths

- **Production Features**
  - 🔐 API key authentication (optional)
  - ⚡ Rate limiting per IP/API key
  - 🏥 Health checks and readiness probes
  - 📊 Prometheus-compatible metrics
  - 🐳 Docker Compose deployment
  - 📝 Comprehensive logging
  - 🔒 Security headers and input validation
  - 🌐 CORS configuration

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     Frontend (Streamlit)                    │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐     │
│  │   Chat UI    │  │  KG Viz      │  │  Debug Mode  │     │
│  └──────────────┘  └──────────────┘  └──────────────┘     │
└───────────────────────────┬─────────────────────────────────┘
                            │
┌───────────────────────────▼─────────────────────────────────┐
│              FastAPI Backend (REST API)                      │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐     │
│  │  Security    │  │  Rate Limit  │  │  Health      │     │
│  │  Middleware  │  │  Middleware  │  │  Endpoints   │     │
│  └──────────────┘  └──────────────┘  └──────────────┘     │
└───────────────────────────┬─────────────────────────────────┘
                            │
┌───────────────────────────▼─────────────────────────────────┐
│                    Agent System                              │
│  ┌─────────────────────────────────────────────────────┐   │
│  │  Multi-Agent Orchestrator (Plan-Execute-Report)     │   │
│  │  ┌──────────┐  ┌──────────┐  ┌──────────┐          │   │
│  │  │ Planner  │→ │ Executor │→ │ Reporter │          │   │
│  │  └──────────┘  └──────────┘  └──────────┘          │   │
│  └─────────────────────────────────────────────────────┘   │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐                 │
│  │  Search  │  │  Cache   │  │  Tools   │                 │
│  │  Module  │  │  Manager │  │ Registry │                 │
│  └──────────┘  └──────────┘  └──────────┘                 │
└───────────────────────────┬─────────────────────────────────┘
                            │
┌───────────────────────────▼─────────────────────────────────┐
│              Knowledge Graph (Neo4j)                         │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐                 │
│  │ Entities │  │ Relations│  │Community │                 │
│  │          │  │          │  │Detection │                 │
│  └──────────┘  └──────────┘  └──────────┘                 │
└─────────────────────────────────────────────────────────────┘
```

---

## 🚀 Quick Start

### Prerequisites

- Python 3.10+
- Docker & Docker Compose (for Neo4j)
- OpenAI API key (or compatible API endpoint)

### Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/yourusername/graph-rag-agent.git
   cd graph-rag-agent
   ```

2. **Run setup script**
   ```bash
   chmod +x scripts/setup.sh
   ./scripts/setup.sh
   ```

3. **Configure environment**
   ```bash
   cp .env.example .env
   # Edit .env with your API keys and settings
   ```

4. **Start services**
   ```bash
   # Development mode
   ./scripts/start.sh dev
   
   # Or with Docker
   ./scripts/start.sh docker
   ```

5. **Build knowledge graph**
   ```bash
   # Place your documents in the files/ directory
   python graphrag_agent/integrations/build/main.py
   ```

6. **Access the application**
   - API: http://localhost:8000/docs
   - Frontend: http://localhost:8501
   - Neo4j Browser: http://localhost:7474

---

## ⚙️ Configuration

### Environment Variables

Key configuration options (see `.env.example` for full list):

```env
# LLM Configuration
OPENAI_API_KEY=sk-your-key-here
OPENAI_BASE_URL=http://localhost:13000/v1
OPENAI_LLM_MODEL=gpt-4o
OPENAI_EMBEDDINGS_MODEL=text-embedding-3-large

# Neo4j Database
NEO4J_URI=neo4j://localhost:7687
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=your-password

# Security (Optional)
API_SECRET_KEY=your-secret-key
RATE_LIMIT_PER_MINUTE=60
CORS_ORIGINS=http://localhost:8501

# Knowledge Graph Customization
KG_THEME=Your Domain Name
KG_ENTITY_TYPES=Person,Organization,Document,Concept
KG_RELATIONSHIP_TYPES=Related To,Part Of,Created By
```

### Customizing Entity/Relationship Types

Edit `graphrag_agent/config/settings.py` or use environment variables:

```python
# Via environment variable
KG_ENTITY_TYPES=Person,Organization,Location,Event

# Or in code
entity_types = [
    "Person",
    "Organization",
    "Location",
    "Event",
]
```

---

## 📖 Usage Examples

### Python API

```python
from graphrag_agent.agents.fusion_agent import FusionGraphRAGAgent

# Initialize agent
agent = FusionGraphRAGAgent()

# Simple query
answer = agent.ask("What are the main topics in the knowledge base?")
print(answer)

# With streaming
async for chunk in agent.ask_stream("Explain the relationships"):
    print(chunk, end="", flush=True)
```

### REST API

```bash
# Health check
curl http://localhost:8000/api/v1/health

# Chat query
curl -X POST http://localhost:8000/api/v1/chat \
  -H "Content-Type: application/json" \
  -H "X-API-Key: your-key" \
  -d '{
    "message": "What are the key concepts?",
    "session_id": "user123",
    "agent_type": "hybrid_agent"
  }'

# Streaming chat
curl -X POST http://localhost:8000/api/v1/chat/stream \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Explain the process",
    "session_id": "user123"
  }'
```

### Frontend

```bash
# Start Streamlit frontend
streamlit run frontend/app.py
```

Access at http://localhost:8501

---

## 📚 API Reference

### Health & Status

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/v1/health` | GET | Basic health check |
| `/api/v1/ready` | GET | Readiness probe (checks dependencies) |
| `/api/v1/status` | GET | Detailed system status |
| `/api/v1/metrics` | GET | Prometheus metrics |

### Chat

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/v1/chat` | POST | Non-streaming chat |
| `/api/v1/chat/stream` | POST | Streaming chat (SSE) |
| `/api/v1/clear` | POST | Clear chat history |

### Knowledge Graph

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/v1/kg/entities` | GET/POST | Entity operations |
| `/api/v1/kg/relations` | GET/POST | Relation operations |
| `/api/v1/kg/reasoning` | POST | Graph reasoning queries |

See [API Documentation](http://localhost:8000/docs) for full details.

---

## 🧪 Testing

```bash
# Run unit tests
python -m unittest discover test -v

# Test specific agent
python test/test_deep_agent.py

# Test cache system
python test/test_cache_system.py
```

---

## 🐳 Docker Deployment

### Production Stack

```bash
# Start all services
docker compose -f docker-compose.prod.yaml up -d

# View logs
docker compose -f docker-compose.prod.yaml logs -f

# Stop services
docker compose -f docker-compose.prod.yaml down
```

### Services

- **API Server**: Port 8000
- **Frontend**: Port 8501
- **Neo4j**: Ports 7474 (HTTP), 7687 (Bolt)

---

## 📊 Evaluation

The project includes a comprehensive evaluation system with 20+ metrics:

```bash
cd graphrag_agent/evaluation/test
python evaluate_answers.py
```

Metrics include:
- Answer quality (relevance, completeness, accuracy)
- Retrieval performance (precision, recall, F1)
- Graph quality (entity coverage, relationship accuracy)
- Deep research evaluation (reasoning depth, evidence quality)

---

## 🏗️ Project Structure

```
graph-rag-agent/
├── graphrag_agent/          # Core package
│   ├── agents/              # Agent implementations
│   │   ├── multi_agent/     # Plan-Execute-Report system
│   │   └── ...
│   ├── graph/               # Knowledge graph construction
│   ├── search/               # Search strategies
│   ├── cache_manager/       # Caching system
│   └── ...
├── server/                   # FastAPI backend
│   ├── routers/             # API routes
│   ├── services/            # Business logic
│   └── server_config/       # Server configuration
├── frontend/                 # Streamlit UI
├── test/                     # Test suite
├── scripts/                  # Setup and startup scripts
└── docker-compose.prod.yaml  # Production deployment
```

---

## 🔧 Development

### Setup Development Environment

```bash
# Create virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt
pip install -e .

# Install development dependencies
pip install black isort pytest pytest-cov
```

### Code Style

```bash
# Format code
black .
isort .

# Run linter
pylint graphrag_agent/
```

---

## 🤝 Contributing

Contributions are welcome! Please follow these steps:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

### Contribution Guidelines

- Follow PEP 8 style guide
- Add tests for new features
- Update documentation
- Ensure all tests pass

---

## 📝 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## 🙏 Acknowledgments

- [GraphRAG](https://github.com/microsoft/graphrag) - Microsoft's GraphRAG framework
- [Neo4j](https://neo4j.com/) - Graph database
- [LangChain](https://www.langchain.com/) - LLM framework
- [FastAPI](https://fastapi.tiangolo.com/) - Modern web framework
- [Streamlit](https://streamlit.io/) - Frontend framework

---

## 📞 Support

- 📖 [Documentation](./assets/start.md)
- 🐛 [Issue Tracker](https://github.com/yourusername/graph-rag-agent/issues)
- 💬 [Discussions](https://github.com/yourusername/graph-rag-agent/discussions)

---

## ⭐ Star History

[![Star History Chart](https://api.star-history.com/svg?repos=yourusername/graph-rag-agent&type=Date)](https://www.star-history.com/#yourusername/graph-rag-agent&Date)

---

<div align="center">

**Built with ❤️ for the AI community**

[⬆ Back to Top](#graphrag-agent)

</div>

