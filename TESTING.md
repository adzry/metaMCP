# Testing Guide

This document describes how to test the metaMCP platform.

## Quick Test

Run this command to verify all services are running correctly:

```bash
make health
```

## Manual Testing

### 1. Test Production Backend

```bash
# Health check
curl http://localhost/api/production/health

# Expected: {"status":"ok"}
```

### 2. Test Chat API (with OpenAI)

```bash
# Get your AUTH_TOKEN from .env file
AUTH_TOKEN=$(grep AUTH_TOKEN .env | cut -d '=' -f2)

# Test chat endpoint
curl -X POST http://localhost/api/production/chat \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $AUTH_TOKEN" \
  -d '{
    "message": "Hello, how are you?",
    "model": "chatgpt"
  }'

# Expected: {"conversation_id":"...","reply":"..."}
```

### 3. Test Fullstack LLM App

```bash
# Health check
curl http://localhost/api/llm/health

# Test ChatGPT endpoint
curl -X POST http://localhost/api/llm/chatgpt \
  -H "Content-Type: application/json" \
  -d '{"prompt": "What is the capital of France?"}'

# Expected: {"response":"Paris...","raw":{...}}
```

### 4. Test LangGraph Backend

```bash
# Health check
curl http://localhost/api/langgraph/health

# Test chat with agent
curl -X POST http://localhost/api/langgraph/chat \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Tell me about AI",
    "model": "chatgpt"
  }'

# Expected: {"reply":"..."}
```

### 5. Test Cloud Storage

```bash
# Upload a file
curl -X POST http://localhost/api/langgraph/files/upload \
  -H "Content-Type: application/json" \
  -d '{
    "filename": "test.txt",
    "content": "This is a test file"
  }'

# List files
curl http://localhost/api/langgraph/files/list

# Read file
curl "http://localhost/api/langgraph/files/read?filename=test.txt"
```

## Automated Tests

### Test Script

Run the comprehensive test suite:

```bash
./scripts/test.sh
```

### Load Testing

```bash
# Install Apache Bench if not available
sudo apt-get install apache2-utils

# Test health endpoint (1000 requests, 10 concurrent)
ab -n 1000 -c 10 http://localhost/health

# Test API endpoint
ab -n 100 -c 5 -p test-payload.json -T application/json \
   http://localhost/api/production/health
```

### Integration Tests

Run integration tests with pytest:

```bash
# Install dependencies
pip install pytest requests

# Run tests
pytest tests/
```

## Performance Benchmarks

Expected performance metrics:

- **Health Check**: < 50ms response time
- **Chat API**: 1-5s response time (depends on LLM provider)
- **File Operations**: < 100ms response time
- **Concurrent Requests**: 50+ req/s per backend instance

## Troubleshooting Tests

### Service Not Responding

```bash
# Check if service is running
docker-compose ps

# Check logs
docker-compose logs production-backend

# Restart service
docker-compose restart production-backend
```

### Authentication Errors

```bash
# Verify AUTH_TOKEN is set
grep AUTH_TOKEN .env

# Test without auth (should fail with 401)
curl http://localhost/api/production/chat

# Test with correct token
AUTH_TOKEN=$(grep AUTH_TOKEN .env | cut -d '=' -f2)
curl -H "Authorization: Bearer $AUTH_TOKEN" http://localhost/api/production/chat
```

### API Key Errors

```bash
# Verify API keys are set
docker exec production-backend env | grep API_KEY

# Check logs for API errors
docker-compose logs production-backend | grep -i "api key"
```

## Test Checklist

Before deploying to production, verify:

- [ ] All health endpoints return 200 OK
- [ ] Chat APIs work with at least one LLM provider
- [ ] File upload/download works
- [ ] Authentication is enforced
- [ ] Load balancing distributes requests
- [ ] Services restart automatically on failure
- [ ] Logs are being collected
- [ ] SSL/TLS is configured correctly
- [ ] Backups are working

## Continuous Testing

Set up continuous testing with GitHub Actions:

```yaml
# .github/workflows/test.yml
name: Tests

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Start services
        run: docker-compose up -d
      - name: Wait for services
        run: sleep 30
      - name: Run tests
        run: ./scripts/test.sh
      - name: Cleanup
        run: docker-compose down
```

---

For more information, see [README.md](README.md) and [DEPLOYMENT.md](DEPLOYMENT.md).
