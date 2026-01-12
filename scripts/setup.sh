#!/bin/bash
# GraphRAG Agent - Setup Script
# Usage: ./scripts/setup.sh

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

echo -e "${BLUE}========================================${NC}"
echo -e "${BLUE}   GraphRAG Agent Setup Script${NC}"
echo -e "${BLUE}========================================${NC}"

cd "$PROJECT_ROOT"

# Check Python
echo -e "\n${BLUE}Checking Python installation...${NC}"
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}Error: Python 3 is required${NC}"
    echo "Please install Python 3.10 or higher"
    exit 1
fi

PYTHON_VERSION=$(python3 -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')
echo -e "${GREEN}Python version: $PYTHON_VERSION${NC}"

# Create virtual environment
echo -e "\n${BLUE}Setting up virtual environment...${NC}"
if [ ! -d ".venv" ]; then
    python3 -m venv .venv
    echo -e "${GREEN}Virtual environment created${NC}"
else
    echo -e "${YELLOW}Virtual environment already exists${NC}"
fi

# Activate virtual environment
source .venv/bin/activate
echo -e "${GREEN}Virtual environment activated${NC}"

# Upgrade pip
echo -e "\n${BLUE}Upgrading pip...${NC}"
pip install --upgrade pip

# Install dependencies
echo -e "\n${BLUE}Installing dependencies...${NC}"
pip install -r requirements.txt

# Install package in development mode
echo -e "\n${BLUE}Installing package in development mode...${NC}"
pip install -e .

# Create necessary directories
echo -e "\n${BLUE}Creating directories...${NC}"
mkdir -p cache logs files

# Setup .env file
echo -e "\n${BLUE}Setting up environment configuration...${NC}"
if [ ! -f ".env" ]; then
    if [ -f ".env.example" ]; then
        cp .env.example .env
        echo -e "${GREEN}.env file created from template${NC}"
        echo -e "${YELLOW}Please edit .env and configure your settings:${NC}"
        echo "  - OPENAI_API_KEY: Your OpenAI API key"
        echo "  - OPENAI_BASE_URL: API endpoint (default: OpenAI, or use One-API proxy)"
        echo "  - NEO4J_PASSWORD: Your Neo4j password"
    else
        echo -e "${YELLOW}Warning: .env.example not found${NC}"
    fi
else
    echo -e "${GREEN}.env file already exists${NC}"
fi

# Check for Docker
echo -e "\n${BLUE}Checking Docker installation...${NC}"
if command -v docker &> /dev/null; then
    echo -e "${GREEN}Docker is installed${NC}"
    
    # Start Neo4j if not running
    if ! docker ps | grep -q neo4j; then
        echo -e "\n${BLUE}Starting Neo4j with Docker...${NC}"
        docker compose up -d neo4j
        echo -e "${GREEN}Neo4j started${NC}"
        echo "Waiting for Neo4j to be ready..."
        sleep 15
    else
        echo -e "${GREEN}Neo4j is already running${NC}"
    fi
else
    echo -e "${YELLOW}Docker not found - you'll need to install Neo4j manually${NC}"
fi

echo -e "\n${GREEN}========================================${NC}"
echo -e "${GREEN}   Setup Complete!${NC}"
echo -e "${GREEN}========================================${NC}"
echo ""
echo -e "Next steps:"
echo -e "  1. ${YELLOW}Edit .env${NC} and configure your API keys"
echo -e "  2. ${YELLOW}Start the server:${NC} ./scripts/start.sh dev"
echo -e "  3. ${YELLOW}Build knowledge graph:${NC} python graphrag_agent/integrations/build/main.py"
echo -e "  4. ${YELLOW}Start frontend:${NC} streamlit run frontend/app.py"
echo ""
echo -e "For more information, see ${BLUE}README.md${NC}"

