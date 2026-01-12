#!/bin/bash
# GraphRAG Agent - Startup Script
# Usage: ./scripts/start.sh [dev|prod|docker]

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${BLUE}========================================${NC}"
echo -e "${BLUE}   GraphRAG Agent Startup Script${NC}"
echo -e "${BLUE}========================================${NC}"

# Check for .env file
check_env() {
    if [ ! -f "$PROJECT_ROOT/.env" ]; then
        echo -e "${YELLOW}Warning: .env file not found${NC}"
        echo -e "Creating .env from .env.example..."
        
        if [ -f "$PROJECT_ROOT/.env.example" ]; then
            cp "$PROJECT_ROOT/.env.example" "$PROJECT_ROOT/.env"
            echo -e "${YELLOW}Please edit .env and configure your settings${NC}"
            exit 1
        else
            echo -e "${RED}Error: .env.example not found${NC}"
            exit 1
        fi
    fi
}

# Check Python version
check_python() {
    if ! command -v python3 &> /dev/null; then
        echo -e "${RED}Error: Python 3 is required${NC}"
        exit 1
    fi
    
    PYTHON_VERSION=$(python3 -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')
    echo -e "${GREEN}Python version: $PYTHON_VERSION${NC}"
    
    # Check minimum version (3.10)
    if [[ $(echo "$PYTHON_VERSION < 3.10" | bc -l) -eq 1 ]]; then
        echo -e "${RED}Error: Python 3.10 or higher is required${NC}"
        exit 1
    fi
}

# Check Neo4j
check_neo4j() {
    echo -e "${BLUE}Checking Neo4j connection...${NC}"
    
    source "$PROJECT_ROOT/.env" 2>/dev/null || true
    
    NEO4J_HOST=${NEO4J_URI:-neo4j://localhost:7687}
    NEO4J_HOST=$(echo $NEO4J_HOST | sed 's|neo4j://||' | sed 's|:7687||')
    
    if nc -z "$NEO4J_HOST" 7687 2>/dev/null; then
        echo -e "${GREEN}Neo4j is accessible${NC}"
    else
        echo -e "${YELLOW}Warning: Neo4j not accessible at $NEO4J_HOST:7687${NC}"
        echo -e "Starting Neo4j with Docker Compose..."
        docker compose -f "$PROJECT_ROOT/docker-compose.yaml" up -d neo4j
        echo "Waiting for Neo4j to start..."
        sleep 10
    fi
}

# Development mode
start_dev() {
    echo -e "${BLUE}Starting in development mode...${NC}"
    
    check_env
    check_python
    check_neo4j
    
    cd "$PROJECT_ROOT"
    
    # Activate virtual environment if it exists
    if [ -d ".venv" ]; then
        source .venv/bin/activate
    fi
    
    # Install dependencies
    echo -e "${BLUE}Installing dependencies...${NC}"
    pip install -q -e .
    
    # Start server with reload
    echo -e "${GREEN}Starting development server...${NC}"
    export SERVER_RELOAD=true
    export LOG_LEVEL=DEBUG
    
    cd server
    python main.py
}

# Production mode
start_prod() {
    echo -e "${BLUE}Starting in production mode...${NC}"
    
    check_env
    check_python
    check_neo4j
    
    cd "$PROJECT_ROOT"
    
    # Activate virtual environment if it exists
    if [ -d ".venv" ]; then
        source .venv/bin/activate
    fi
    
    export SERVER_RELOAD=false
    export LOG_LEVEL=INFO
    export ENVIRONMENT=production
    
    echo -e "${GREEN}Starting production server...${NC}"
    cd server
    python main.py
}

# Docker mode
start_docker() {
    echo -e "${BLUE}Starting with Docker Compose...${NC}"
    
    check_env
    
    cd "$PROJECT_ROOT"
    
    echo -e "${BLUE}Building and starting containers...${NC}"
    docker compose -f docker-compose.prod.yaml up --build -d
    
    echo -e "${GREEN}Services started!${NC}"
    echo -e "API: http://localhost:8000"
    echo -e "Frontend: http://localhost:8501"
    echo -e "Neo4j Browser: http://localhost:7474"
    
    echo -e "\n${BLUE}Checking service health...${NC}"
    sleep 10
    
    docker compose -f docker-compose.prod.yaml ps
}

# Stop services
stop_services() {
    echo -e "${BLUE}Stopping services...${NC}"
    cd "$PROJECT_ROOT"
    docker compose -f docker-compose.prod.yaml down
    echo -e "${GREEN}Services stopped${NC}"
}

# Show usage
show_usage() {
    echo "Usage: $0 [command]"
    echo ""
    echo "Commands:"
    echo "  dev      Start in development mode (with hot reload)"
    echo "  prod     Start in production mode"
    echo "  docker   Start all services with Docker Compose"
    echo "  stop     Stop Docker services"
    echo "  help     Show this help message"
    echo ""
    echo "Examples:"
    echo "  $0 dev        # Start development server"
    echo "  $0 docker     # Start with Docker"
}

# Main
case "${1:-dev}" in
    dev)
        start_dev
        ;;
    prod)
        start_prod
        ;;
    docker)
        start_docker
        ;;
    stop)
        stop_services
        ;;
    help|--help|-h)
        show_usage
        ;;
    *)
        echo -e "${RED}Unknown command: $1${NC}"
        show_usage
        exit 1
        ;;
esac

