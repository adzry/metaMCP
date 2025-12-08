#!/bin/bash

# metaMCP Setup Script
# This script sets up the development and production environment

set -e

echo "=========================================="
echo "metaMCP Setup Script"
echo "=========================================="
echo ""

# Check if Docker is installed
if ! command -v docker &> /dev/null; then
    echo "Error: Docker is not installed. Please install Docker first."
    exit 1
fi

# Check if Docker Compose is installed
if ! command -v docker-compose &> /dev/null && ! docker compose version &> /dev/null; then
    echo "Error: Docker Compose is not installed. Please install Docker Compose first."
    exit 1
fi

# Create necessary directories
echo "Creating necessary directories..."
mkdir -p production-agent/backend/data
mkdir -p production-agent/backend/data2
mkdir -p nginx/ssl

# Check if .env file exists
if [ ! -f .env ]; then
    echo ""
    echo "Warning: .env file not found!"
    echo "Copying .env.example to .env..."
    cp .env.example .env
    echo ""
    echo "IMPORTANT: Please edit the .env file and add your API keys before starting the services."
    echo ""
fi

# Create individual service .env files if they don't exist
if [ ! -f production-agent/backend/.env ]; then
    echo "Creating production-agent backend .env..."
    cat > production-agent/backend/.env << 'EOF'
ZAI_API_KEY=${ZAI_API_KEY:-}
OPENAI_API_KEY=${OPENAI_API_KEY:-}
ANTHROPIC_API_KEY=${ANTHROPIC_API_KEY:-}
AUTH_TOKEN=${AUTH_TOKEN:-production-secret-token-change-me}
DB_PATH=/app/data/memory.db
PORT=8000
EOF
fi

if [ ! -f fullstack-llm-app/.env ]; then
    echo "Creating fullstack-llm-app .env..."
    cat > fullstack-llm-app/.env << 'EOF'
ZAI_API_KEY=${ZAI_API_KEY:-}
OPENAI_API_KEY=${OPENAI_API_KEY:-}
ANTHROPIC_API_KEY=${ANTHROPIC_API_KEY:-}
PORT=3001
EOF
fi

if [ ! -f langgraph-multi-llm-app/backend/.env ]; then
    echo "Creating langgraph-multi-llm-app backend .env..."
    cat > langgraph-multi-llm-app/backend/.env << 'EOF'
ZAI_API_KEY=${ZAI_API_KEY:-}
OPENAI_API_KEY=${OPENAI_API_KEY:-}
ANTHROPIC_API_KEY=${ANTHROPIC_API_KEY:-}
PORT=8002
EOF
fi

echo ""
echo "=========================================="
echo "Setup completed successfully!"
echo "=========================================="
echo ""
echo "Next steps:"
echo "1. Edit the .env file with your API keys"
echo "2. Run './scripts/start.sh' to start all services"
echo "3. Visit http://localhost to access the platform"
echo ""
