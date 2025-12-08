# Production‑Grade Multi‑Agent Platform

This repository contains a hardened, scalable, and modular multi‑agent platform designed to run in production.  It builds on the concepts of the cloud‑storage and GitHub agents delivered previously, adding robust security, high availability, persistent agent memory, automated deployment pipelines, and an extensible UI for building and running workflows.

## Highlights

* **Secure architecture** – token‑based authentication, environment‑driven secrets, and pluggable auth providers.
* **High availability and load balancing** – multiple replicas behind Nginx reverse proxy; Docker Compose orchestration.
* **Agent memory with storage** – conversation state and summaries stored in SQLite; placeholder for vector embeddings when optional libraries are available.
* **Auto‑deployment pipeline** – GitHub Actions workflow builds containers, runs unit tests, and deploys to your container registry/hosting.
* **UI for MCP workflows** – web interface to design, run, and monitor agent workflows, served statically.
* **Autonomous action chains** – LangGraph agent exposed as an MCP service; agents can call other agents via the MCP gateway.

## Architecture Overview

```
Browser ↔ Nginx ↔ MCP Gateway ↔ Multiple MCP Services
                                ├─ GitHub MCP (Node.js)
                                ├─ Cloud Storage MCP (Python/FastAPI)
                                └─ LangGraph MCP (Python/FastAPI)

       ↘ backend/main.py – central FastAPI service for chat, memory and file APIs
```

### Components

| Directory | Description |
|-----------|-------------|
| `backend/` | A FastAPI service that exposes LLM chat, cloud file storage, memory, and LangGraph execution via REST.  It implements token‑based authentication, stores conversations in a SQLite database, and defines a simple memory manager. |
| `mcp-gateway/` | A Node/Express server that acts as a single entry point for ChatGPT and other clients.  It registers multiple remote MCP services (cloud, GitHub, LangGraph) and forwards requests to them. |
| `frontend/` | A static web application (HTML/JavaScript) for designing and executing workflows.  It calls the backend and displays intermediate and final results. |
| `.github/workflows/` | Contains a GitHub Actions workflow that builds and tests all services, builds Docker images, and deploys them to your registry or hosting provider. |
| `docker-compose.yml` | Defines multi‑service orchestration with multiple replicas, load balancing via Nginx, and environment variables for secrets. |

## Getting Started

1. **Clone and set up environment variables** – copy `backend/.env.example` to `backend/.env` and provide API keys, database paths, and authentication tokens.  Provide a `GITHUB_TOKEN` environment variable for the GitHub MCP server.
2. **Install dependencies** – run `pip install -r backend/requirements.txt` and `npm install` inside `mcp-gateway/`.
3. **Run locally** – start `docker-compose up` to launch all services with load balancing.  Alternatively run each service individually for development.
4. **Access the UI** – open `frontend/index.html` in your browser or serve it statically.  Use the workflow builder to orchestrate multi‑step agent tasks.
5. **Deploy** – adjust the GitHub Actions workflow to target your container registry and cloud platform (e.g. AWS ECS, GCP Cloud Run).  Push to your main branch to trigger automatic builds and deployment.

### Extending

* Add new MCP services by registering them in `mcp-gateway/server.js`.
* Replace the naive memory store with a vector database by implementing the `get_embedding` and `search_by_embedding` functions in `backend/memory.py`.
* Add UI components for new agent tools – simply expose new endpoints in `backend/main.py` and create controls in `frontend`.  Use the existing workflow engine to chain them together.
