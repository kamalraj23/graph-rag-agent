#!/bin/bash
# Script to push GraphRAG Agent to GitHub
# Usage: ./scripts/push_to_github.sh

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

cd "$PROJECT_ROOT"

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
RED='\033[0;31m'
NC='\033[0m'

echo -e "${BLUE}========================================${NC}"
echo -e "${BLUE}   Pushing to GitHub${NC}"
echo -e "${BLUE}========================================${NC}"

# Check if git is initialized
if [ ! -d ".git" ]; then
    echo -e "${YELLOW}Initializing git repository...${NC}"
    git init
fi

# Check git config
if ! git config user.name > /dev/null 2>&1; then
    echo -e "${YELLOW}Git user.name not configured${NC}"
    read -p "Enter your name: " git_name
    git config user.name "$git_name"
fi

if ! git config user.email > /dev/null 2>&1; then
    echo -e "${YELLOW}Git user.email not configured${NC}"
    read -p "Enter your email: " git_email
    git config user.email "$git_email"
fi

# Check if .env exists and warn
if [ -f ".env" ]; then
    echo -e "${GREEN}✓ .env file found (will be ignored by .gitignore)${NC}"
else
    echo -e "${YELLOW}⚠ .env file not found - make sure to create it from .env.example${NC}"
fi

# Add all files
echo -e "\n${BLUE}Adding files to git...${NC}"
git add .

# Check what will be committed
echo -e "\n${BLUE}Files to be committed:${NC}"
git status --short | head -20

# Check if there are changes
if git diff --staged --quiet; then
    echo -e "${YELLOW}No changes to commit${NC}"
    read -p "Do you want to continue anyway? (y/n) " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        exit 0
    fi
fi

# Make initial commit
echo -e "\n${BLUE}Creating initial commit...${NC}"
git commit -m "Initial commit: GraphRAG Agent - Production-ready knowledge graph RAG system

- Multi-agent collaboration with Plan-Execute-Report architecture
- Knowledge graph construction with entity disambiguation
- DeepSearch integration with evidence tracking
- Production features: security, monitoring, health checks
- Docker deployment support
- Comprehensive evaluation system"

# Rename branch to main
echo -e "\n${BLUE}Renaming branch to main...${NC}"
current_branch=$(git branch --show-current 2>/dev/null || echo "master")
if [ "$current_branch" != "main" ]; then
    git branch -M main
fi

# Add remote
echo -e "\n${BLUE}Adding remote origin...${NC}"
if git remote get-url origin > /dev/null 2>&1; then
    echo -e "${YELLOW}Remote 'origin' already exists${NC}"
    current_url=$(git remote get-url origin)
    echo "Current URL: $current_url"
    read -p "Do you want to update it? (y/n) " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        git remote set-url origin https://github.com/kamalraj23/graph-rag-agent.git
    fi
else
    git remote add origin https://github.com/kamalraj23/graph-rag-agent.git
fi

# Verify remote
echo -e "\n${BLUE}Remote configuration:${NC}"
git remote -v

# Push to GitHub
echo -e "\n${BLUE}Pushing to GitHub...${NC}"
echo -e "${YELLOW}This will push to: https://github.com/kamalraj23/graph-rag-agent.git${NC}"
read -p "Continue? (y/n) " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    git push -u origin main
    echo -e "\n${GREEN}========================================${NC}"
    echo -e "${GREEN}   Successfully pushed to GitHub!${NC}"
    echo -e "${GREEN}========================================${NC}"
    echo -e "\nRepository URL: ${BLUE}https://github.com/kamalraj23/graph-rag-agent${NC}"
else
    echo -e "${YELLOW}Push cancelled${NC}"
fi

