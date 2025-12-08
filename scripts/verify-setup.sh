#!/bin/bash

# metaMCP Setup Verification Script
# Verifies that everything is configured correctly

set -e

echo "=========================================="
echo "metaMCP Setup Verification"
echo "=========================================="
echo ""

# Colors
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m'

PASSED=0
FAILED=0
WARNINGS=0

check() {
    local name=$1
    local command=$2
    local required=$3
    
    echo -n "Checking $name... "
    
    if eval "$command" > /dev/null 2>&1; then
        echo -e "${GREEN}✓${NC}"
        ((PASSED++))
        return 0
    else
        if [ "$required" = "true" ]; then
            echo -e "${RED}✗ FAILED${NC}"
            ((FAILED++))
        else
            echo -e "${YELLOW}⚠ WARNING${NC}"
            ((WARNINGS++))
        fi
        return 1
    fi
}

# Check Docker
check "Docker installation" "docker --version" "true"
check "Docker Compose installation" "docker-compose --version" "true"
check "Docker daemon running" "docker ps" "true"

# Check files
check ".env file exists" "test -f .env" "true"
check "docker-compose.yml exists" "test -f docker-compose.yml" "true"
check "Makefile exists" "test -f Makefile" "true"
check "nginx configuration exists" "test -f nginx/nginx.conf" "true"

# Check directories
check "Production backend directory" "test -d production-agent/backend" "true"
check "Data directory created" "test -d production-agent/backend/data" "true"
check "Data2 directory created" "test -d production-agent/backend/data2" "true"
check "Scripts directory" "test -d scripts" "true"
check "Nginx SSL directory" "test -d nginx/ssl" "true"

# Check scripts
check "Setup script executable" "test -x scripts/setup.sh" "true"
check "Start script executable" "test -x scripts/start.sh" "true"
check "Stop script executable" "test -x scripts/stop.sh" "true"
check "Test script executable" "test -x scripts/test.sh" "true"

# Check environment variables
echo ""
echo "Checking environment variables..."

source .env 2>/dev/null || true

if [ -z "$OPENAI_API_KEY" ] && [ -z "$ANTHROPIC_API_KEY" ] && [ -z "$ZAI_API_KEY" ]; then
    echo -e "${YELLOW}⚠ WARNING: No API keys configured${NC}"
    echo "  Please add at least one API key to .env file"
    ((WARNINGS++))
else
    echo -e "${GREEN}✓ At least one API key configured${NC}"
    ((PASSED++))
fi

if [ "$AUTH_TOKEN" = "production-secret-token-please-change-me-in-production" ] || \
   [ "$AUTH_TOKEN" = "production-secret-token-change-me" ]; then
    echo -e "${YELLOW}⚠ WARNING: Using default AUTH_TOKEN${NC}"
    echo "  Generate a secure token: openssl rand -hex 32"
    ((WARNINGS++))
else
    echo -e "${GREEN}✓ AUTH_TOKEN configured${NC}"
    ((PASSED++))
fi

# Check Dockerfiles
echo ""
echo "Checking Dockerfiles..."
check "Production backend Dockerfile" "test -f production-agent/backend/Dockerfile" "true"
check "MCP gateway Dockerfile" "test -f production-agent/mcp-gateway/Dockerfile" "true"
check "Fullstack LLM Dockerfile" "test -f fullstack-llm-app/Dockerfile" "true"
check "LangGraph backend Dockerfile" "test -f langgraph-multi-llm-app/backend/Dockerfile" "true"
check "GitHub MCP Dockerfile" "test -f github-mcp-http/Dockerfile" "true"

# Check documentation
echo ""
echo "Checking documentation..."
check "README.md" "test -f README.md" "true"
check "QUICKSTART.md" "test -f QUICKSTART.md" "true"
check "DEPLOYMENT.md" "test -f DEPLOYMENT.md" "true"
check "TESTING.md" "test -f TESTING.md" "true"
check "TROUBLESHOOTING.md" "test -f TROUBLESHOOTING.md" "true"

# Summary
echo ""
echo "=========================================="
echo "Verification Summary"
echo "=========================================="
echo -e "Passed:   ${GREEN}$PASSED${NC}"
echo -e "Failed:   ${RED}$FAILED${NC}"
echo -e "Warnings: ${YELLOW}$WARNINGS${NC}"
echo ""

if [ $FAILED -eq 0 ]; then
    echo -e "${GREEN}✓ Setup verification complete!${NC}"
    echo ""
    echo "Next steps:"
    if [ $WARNINGS -gt 0 ]; then
        echo "1. Address the warnings above"
        echo "2. Add your API keys to .env"
        echo "3. Run: make start"
    else
        echo "1. Run: make start"
        echo "2. Visit: http://localhost"
    fi
    echo ""
    exit 0
else
    echo -e "${RED}✗ Setup verification failed!${NC}"
    echo ""
    echo "Please fix the errors above and run this script again."
    echo ""
    exit 1
fi
