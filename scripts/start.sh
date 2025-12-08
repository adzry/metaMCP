#!/bin/bash

# metaMCP Start Script
# Starts all services using Docker Compose

set -e

echo "=========================================="
echo "Starting metaMCP Platform"
echo "=========================================="
echo ""

# Check if .env file exists
if [ ! -f .env ]; then
    echo "Error: .env file not found!"
    echo "Please run './scripts/setup.sh' first."
    exit 1
fi

# Load environment variables
export $(cat .env | grep -v '^#' | xargs)

# Start services
echo "Building and starting all services..."
docker-compose up --build -d

echo ""
echo "Waiting for services to be ready..."
sleep 10

echo ""
echo "=========================================="
echo "metaMCP Platform Started Successfully!"
echo "=========================================="
echo ""
echo "Services running:"
echo "  - Production Agent:      http://localhost"
echo "  - Fullstack LLM App:     http://localhost/llm/"
echo "  - LangGraph Multi-LLM:   http://localhost/langgraph/"
echo "  - MCP Gateway API:       http://localhost/api/mcp/"
echo "  - Production API:        http://localhost/api/production/"
echo ""
echo "To view logs: docker-compose logs -f"
echo "To stop: ./scripts/stop.sh"
echo ""
