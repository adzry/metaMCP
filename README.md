# metaMCP - Production-Grade Multi-Agent Platform

metaMCP is a comprehensive, production-ready platform that combines multiple AI agent systems, LLM interfaces, and Model Context Protocol (MCP) services into a unified, scalable architecture.

## 🚀 Features

### Multi-Service Architecture
- **Production Agent Platform**: Hardened multi-agent system with memory, authentication, and workflow orchestration
- **Fullstack LLM App**: Multi-model chat interface supporting OpenAI, Anthropic, and Z.AI GLM-4.6
- **LangGraph Multi-LLM**: Advanced agent workflows with LangGraph and cloud storage integration
- **MCP Gateway**: Unified gateway for multiple MCP services (GitHub, Cloud Storage, LangGraph)

### Production Features
- ✅ **High Availability**: Load-balanced backend with multiple replicas
- ✅ **Security**: Token-based authentication, environment-driven secrets
- ✅ **Scalability**: Docker Compose orchestration with Nginx reverse proxy
- ✅ **Persistence**: SQLite-based agent memory and conversation storage
- ✅ **Monitoring**: Health checks and comprehensive logging
- ✅ **CI/CD Ready**: GitHub Actions workflows for automated deployment

## 📋 Prerequisites

- **Docker** (v20.10 or later)
- **Docker Compose** (v2.0 or later)
- **API Keys** from at least one provider:
  - [OpenAI API Key](https://platform.openai.com/)
  - [Anthropic API Key](https://www.anthropic.com/)
  - [Z.AI API Key](https://docs.z.ai/)
- **GitHub Token** (optional, for GitHub MCP features)

## 🛠️ Quick Start

### 1. Setup

Run the setup script to initialize the environment:

```bash
./scripts/setup.sh
```

This will:
- Create necessary directories
- Generate `.env` files for all services
- Prepare the environment for deployment

### 2. Configure API Keys

Edit the `.env` file in the root directory and add your API keys:

```bash
nano .env  # or use your preferred editor
```

```env
# Required: At least one LLM provider
OPENAI_API_KEY=sk-...
ANTHROPIC_API_KEY=sk-ant-...
ZAI_API_KEY=...

# Optional: For GitHub integration
GITHUB_TOKEN=ghp_...

# Security: Change in production
AUTH_TOKEN=your-secure-random-token-here
```

### 3. Start the Platform

```bash
./scripts/start.sh
```

The platform will build all Docker images and start all services.

### 4. Access the Applications

Once started, access the following interfaces:

- **Production Agent UI**: http://localhost
- **Fullstack LLM Chat**: http://localhost/llm/
- **LangGraph Workflows**: http://localhost/langgraph/
- **Health Check**: http://localhost/health

## 📁 Project Structure

```
metaMCP/
├── production-agent/          # Main production agent platform
│   ├── backend/               # FastAPI backend with memory & LLM
│   ├── frontend/              # Web UI for workflows
│   ├── mcp-gateway/           # MCP service gateway
│   └── docker-compose.yml     # Service orchestration
│
├── fullstack-llm-app/         # Multi-model LLM chat interface
│   ├── server.js              # Express server
│   ├── public/                # Frontend HTML/JS
│   └── Dockerfile
│
├── langgraph-multi-llm-app/   # LangGraph-based agent system
│   ├── backend/               # FastAPI with LangGraph
│   ├── frontend/              # Workflow visualization
│   └── Dockerfile
│
├── github-mcp-http/           # GitHub MCP server
│   ├── server.mjs
│   └── Dockerfile
│
├── nginx/                     # Reverse proxy configuration
│   ├── nginx.conf             # Main config with load balancing
│   └── ssl/                   # SSL certificates (for HTTPS)
│
├── scripts/                   # Management scripts
│   ├── setup.sh               # Initial setup
│   ├── start.sh               # Start all services
│   ├── stop.sh                # Stop all services
│   ├── logs.sh                # View logs
│   └── deploy-production.sh   # Production deployment
│
├── docker-compose.yml         # Unified orchestration
├── .env.example               # Environment template
└── README.md                  # This file
```

## 🔧 Management Commands

### Start Services
```bash
./scripts/start.sh
```

### Stop Services
```bash
./scripts/stop.sh
```

### View Logs
```bash
# All services
./scripts/logs.sh

# Specific service
./scripts/logs.sh production-backend
./scripts/logs.sh nginx-proxy
```

### Production Deployment
```bash
./scripts/deploy-production.sh
```

This script will:
- Validate environment configuration
- Generate secure auth tokens
- Build optimized production images
- Deploy with health checks

## 🔐 Security Best Practices

### Before Production Deployment

1. **Change Default Tokens**
   ```bash
   # Generate a secure token
   openssl rand -hex 32
   # Update in .env
   AUTH_TOKEN=<generated-token>
   ```

2. **Enable HTTPS**
   - Obtain SSL certificates (Let's Encrypt, etc.)
   - Place certificates in `nginx/ssl/`
   - Uncomment HTTPS configuration in `nginx/nginx.conf`

3. **Secure Environment Files**
   ```bash
   # Restrict access to .env files
   chmod 600 .env
   chmod 600 production-agent/backend/.env
   chmod 600 fullstack-llm-app/.env
   chmod 600 langgraph-multi-llm-app/backend/.env
   ```

4. **Configure Firewall**
   ```bash
   # Allow only HTTP/HTTPS
   ufw allow 80/tcp
   ufw allow 443/tcp
   ufw enable
   ```

## 🏗️ Architecture

### Service Communication

```
Internet
   ↓
[Nginx Reverse Proxy] :80, :443
   ↓
   ├─→ [Production Agent Frontend]        (Static Files)
   ├─→ [Production Backend] :8000         (Load Balanced)
   ├─→ [Production Backend Replica] :8000
   ├─→ [MCP Gateway] :8080
   │    ├─→ [GitHub MCP] :3000
   │    ├─→ [LangGraph Backend] :8002
   │    └─→ [Cloud Storage MCP]
   ├─→ [Fullstack LLM] :3001
   └─→ [LangGraph Backend] :8002
```

### Load Balancing

Nginx uses `least_conn` algorithm to distribute requests across backend replicas:
- Primary backend: `production-backend:8000`
- Replica backend: `production-backend-replica:8000`
- Automatic failover with health checks

## 🔌 API Endpoints

### Production Agent API
- `POST /api/production/chat` - Chat with LLM agents
- `GET /api/production/memory` - Retrieve conversation memory
- `POST /api/production/workflow` - Execute agent workflows

### MCP Gateway API
- `POST /api/mcp/github/*` - GitHub operations
- `POST /api/mcp/cloud/*` - Cloud storage operations
- `POST /api/mcp/langgraph/*` - LangGraph workflows

### Fullstack LLM API
- `POST /api/llm/chat` - Multi-model chat

### LangGraph API
- `POST /api/langgraph/execute` - Execute agent graph
- `GET /api/langgraph/status` - Check execution status

## 📊 Monitoring & Debugging

### Health Checks
```bash
# Platform health
curl http://localhost/health

# Individual services
docker-compose ps
```

### View Service Logs
```bash
# All services
docker-compose logs -f

# Specific service
docker-compose logs -f production-backend
docker-compose logs -f nginx-proxy
docker-compose logs -f mcp-gateway
```

### Resource Usage
```bash
# Container stats
docker stats

# Disk usage
docker system df
```

## 🚀 Scaling

### Add More Backend Replicas

Edit `docker-compose.yml` and add additional backend services:

```yaml
production-backend-3:
  build: ./production-agent/backend
  container_name: production-backend-3
  env_file:
    - ./production-agent/backend/.env
  environment:
    - PORT=8000
  volumes:
    - ./production-agent/backend/data3:/app/data
  restart: unless-stopped
  networks:
    - metamcp-network
```

Update `nginx/nginx.conf` to include the new replica:

```nginx
upstream production_backend {
    least_conn;
    server production-backend:8000;
    server production-backend-replica:8000;
    server production-backend-3:8000;
}
```

## 🧪 Development Mode

For local development without Docker:

### Production Agent Backend
```bash
cd production-agent/backend
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

### Fullstack LLM App
```bash
cd fullstack-llm-app
npm install
npm start
```

### LangGraph Backend
```bash
cd langgraph-multi-llm-app/backend
pip install -r requirements.txt
uvicorn server:app --reload --port 8002
```

## 📝 Environment Variables Reference

| Variable | Description | Required | Default |
|----------|-------------|----------|---------|
| `OPENAI_API_KEY` | OpenAI API key | No* | - |
| `ANTHROPIC_API_KEY` | Anthropic API key | No* | - |
| `ZAI_API_KEY` | Z.AI API key | No* | - |
| `GITHUB_TOKEN` | GitHub personal access token | No | - |
| `AUTH_TOKEN` | Internal service auth token | Yes | - |
| `PORT` | Service-specific port | No | varies |

\* At least one LLM provider API key is required.

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test with `docker-compose up`
5. Submit a pull request

## 📄 License

This project is provided as-is under the MIT License.

## 🆘 Troubleshooting

### Services won't start
```bash
# Check Docker status
docker ps -a

# View error logs
./scripts/logs.sh

# Rebuild images
docker-compose down
docker-compose build --no-cache
docker-compose up
```

### Port conflicts
If port 80 is already in use, edit `docker-compose.yml`:

```yaml
nginx:
  ports:
    - "8080:80"  # Change 80 to any available port
```

### API key errors
Ensure your `.env` file contains valid API keys and is properly loaded:

```bash
# Verify environment
cat .env | grep -v '^#' | grep 'API_KEY'

# Restart services after updating .env
./scripts/stop.sh
./scripts/start.sh
```

### Database locked errors
If SQLite database is locked, ensure only one backend instance uses each database:

```bash
# Clear data directories
rm -rf production-agent/backend/data/*.db
rm -rf production-agent/backend/data2/*.db

# Restart services
./scripts/start.sh
```

## 📞 Support

For issues and questions:
- Check the troubleshooting section above
- Review service logs: `./scripts/logs.sh`
- Ensure all prerequisites are met
- Verify API keys are valid and have sufficient credits

---

Built with ❤️ for production AI deployments
