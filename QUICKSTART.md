# Quick Start Guide

Get metaMCP up and running in 5 minutes!

## Prerequisites

- Docker and Docker Compose installed
- At least one API key (OpenAI, Anthropic, or Z.AI)

## Step 1: Clone and Setup (1 minute)

```bash
# Clone the repository
git clone https://github.com/your-org/metamcp.git
cd metamcp

# Run setup
./scripts/setup.sh
```

## Step 2: Configure API Keys (2 minutes)

Edit the `.env` file and add your API key(s):

```bash
nano .env
```

Add at least one:

```env
OPENAI_API_KEY=sk-...
# or
ANTHROPIC_API_KEY=sk-ant-...
# or
ZAI_API_KEY=...
```

Save and exit (Ctrl+X, Y, Enter).

## Step 3: Start Services (2 minutes)

```bash
./scripts/start.sh
```

Wait for services to start (about 30-60 seconds).

## Step 4: Test It!

Open your browser and visit:

- **Main Dashboard**: http://localhost
- **Multi-Model Chat**: http://localhost/llm/
- **LangGraph Workflows**: http://localhost/langgraph/

### Test with curl:

```bash
# Check health
curl http://localhost/health

# Should return: {"status":"ok"}
```

## Quick Chat Test

```bash
# Get your auth token
AUTH_TOKEN=$(grep AUTH_TOKEN .env | cut -d '=' -f2)

# Send a chat message
curl -X POST http://localhost/api/production/chat \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $AUTH_TOKEN" \
  -d '{
    "message": "Hello! Tell me a joke.",
    "model": "chatgpt"
  }'
```

## What's Running?

```bash
# Check service status
docker-compose ps

# View logs
./scripts/logs.sh
```

## Next Steps

1. **Explore the UIs**: Visit the web interfaces
2. **Read the API docs**: Check out the API endpoints in README.md
3. **Add GitHub integration**: Set `GITHUB_TOKEN` in `.env`
4. **Scale up**: Add more backend replicas in `docker-compose.yml`
5. **Enable HTTPS**: Follow the SSL setup in DEPLOYMENT.md

## Common Issues

### Port 80 already in use?

Edit `docker-compose.yml` and change the nginx port:

```yaml
nginx:
  ports:
    - "8080:80"  # Change 80 to 8080
```

Then access at http://localhost:8080

### Services not starting?

```bash
# Check logs
./scripts/logs.sh

# Rebuild
docker-compose down
docker-compose build --no-cache
docker-compose up
```

### API key errors?

Make sure your API keys are valid and have credits available.

## Stop Services

```bash
./scripts/stop.sh
```

## Need Help?

- Check the full [README.md](README.md)
- See [TROUBLESHOOTING.md](TROUBLESHOOTING.md)
- Read [DEPLOYMENT.md](DEPLOYMENT.md) for production setup

---

**You're all set! 🚀** Start building with metaMCP!
