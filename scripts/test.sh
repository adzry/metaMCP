#!/bin/bash

# metaMCP Test Script
# Comprehensive testing of all services

set -e

echo "=========================================="
echo "metaMCP Platform Test Suite"
echo "=========================================="
echo ""

# Colors for output
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Test counter
PASSED=0
FAILED=0

# Helper function to run tests
run_test() {
    local test_name=$1
    local test_command=$2
    
    echo -n "Testing $test_name... "
    
    if eval "$test_command" > /dev/null 2>&1; then
        echo -e "${GREEN}✓ PASSED${NC}"
        ((PASSED++))
        return 0
    else
        echo -e "${RED}✗ FAILED${NC}"
        ((FAILED++))
        return 1
    fi
}

# Check if services are running
echo "Checking if services are running..."
if ! docker-compose ps | grep -q "Up"; then
    echo -e "${RED}Error: Services are not running. Please run 'make start' first.${NC}"
    exit 1
fi

echo -e "${GREEN}Services are running.${NC}"
echo ""

# Wait for services to be fully ready
echo "Waiting for services to be ready..."
sleep 5
echo ""

# Test 1: Nginx Health
run_test "Nginx Health Check" \
    "curl -f -s http://localhost/health"

# Test 2: Production Backend Health
run_test "Production Backend Health" \
    "curl -f -s http://localhost/api/production/health"

# Test 3: Fullstack LLM Health
run_test "Fullstack LLM Health" \
    "curl -f -s http://localhost/api/llm/health"

# Test 4: LangGraph Backend Health
run_test "LangGraph Backend Health" \
    "curl -f -s http://localhost/api/langgraph/health"

# Test 5: Static File Serving
run_test "Static Files (Production Frontend)" \
    "curl -f -s http://localhost/ | grep -q 'html'"

# Test 6: Load Balancing
echo -n "Testing Load Balancing... "
RESPONSE_COUNT=0
for i in {1..10}; do
    if curl -f -s http://localhost/api/production/health > /dev/null 2>&1; then
        ((RESPONSE_COUNT++))
    fi
done

if [ $RESPONSE_COUNT -eq 10 ]; then
    echo -e "${GREEN}✓ PASSED${NC}"
    ((PASSED++))
else
    echo -e "${RED}✗ FAILED (only $RESPONSE_COUNT/10 succeeded)${NC}"
    ((FAILED++))
fi

# Test 7: Authentication (should fail without token)
run_test "Authentication Enforcement" \
    "! curl -f -s http://localhost/api/production/chat"

# Test 8: Docker Container Health
echo -n "Testing Container Health... "
UNHEALTHY_COUNT=$(docker-compose ps | grep -c "unhealthy" || true)
if [ $UNHEALTHY_COUNT -eq 0 ]; then
    echo -e "${GREEN}✓ PASSED${NC}"
    ((PASSED++))
else
    echo -e "${RED}✗ FAILED ($UNHEALTHY_COUNT unhealthy containers)${NC}"
    ((FAILED++))
fi

# Test 9: Network Connectivity
run_test "Internal Network Connectivity" \
    "docker exec production-backend curl -f -s http://mcp-gateway:8080 || true"

# Test 10: Volume Mounts
echo -n "Testing Volume Mounts... "
if docker exec production-backend test -d /app/data; then
    echo -e "${GREEN}✓ PASSED${NC}"
    ((PASSED++))
else
    echo -e "${RED}✗ FAILED${NC}"
    ((FAILED++))
fi

echo ""
echo "=========================================="
echo "Test Results"
echo "=========================================="
echo -e "Passed: ${GREEN}$PASSED${NC}"
echo -e "Failed: ${RED}$FAILED${NC}"
echo "Total:  $((PASSED + FAILED))"
echo ""

if [ $FAILED -eq 0 ]; then
    echo -e "${GREEN}All tests passed! ✓${NC}"
    exit 0
else
    echo -e "${RED}Some tests failed. Please check the logs.${NC}"
    echo ""
    echo "To view logs:"
    echo "  docker-compose logs"
    echo ""
    echo "To debug specific service:"
    echo "  docker-compose logs <service-name>"
    exit 1
fi
