# Troubleshooting Guide

Common issues and their solutions for metaMCP.

## Table of Contents

- [Services Won't Start](#services-wont-start)
- [API Key Errors](#api-key-errors)
- [Authentication Issues](#authentication-issues)
- [Performance Problems](#performance-problems)
- [Network Issues](#network-issues)
- [Database Errors](#database-errors)
- [SSL/TLS Issues](#ssltls-issues)
- [Container Issues](#container-issues)

## Services Won't Start

### Symptom: Docker Compose fails to start services

**Check Docker status:**
```bash
docker --version
docker-compose --version
docker ps
```

**Solution 1: Restart Docker**
```bash
sudo systemctl restart docker
docker-compose down
docker-compose up -d
```

**Solution 2: Clear Docker cache**
```bash
docker-compose down -v
docker system prune -a -f
docker-compose build --no-cache
docker-compose up -d
```

**Solution 3: Check disk space**
```bash
df -h
# If disk is full, clean up
docker system prune -a --volumes -f
```

### Symptom: Port already in use

**Error message:**
```
Error starting userland proxy: listen tcp4 0.0.0.0:80: bind: address already in use
```

**Find what's using the port:**
```bash
sudo lsof -i :80
# or
sudo netstat -tulpn | grep :80
```

**Solutions:**
- Kill the process using the port
- Change port in `docker-compose.yml`:
  ```yaml
  nginx:
    ports:
      - "8080:80"  # Use 8080 instead of 80
  ```

### Symptom: Container exits immediately

**Check logs:**
```bash
docker-compose logs production-backend
docker-compose logs <service-name>
```

**Common causes:**
- Missing environment variables
- Invalid configuration
- Port conflicts

**Solution:**
```bash
# Verify .env file exists and has correct values
cat .env

# Check container exit code
docker ps -a

# Restart specific service
docker-compose restart production-backend
```

## API Key Errors

### Symptom: "API key not set" or "Invalid API key"

**Verify environment variables:**
```bash
# Check .env file
cat .env | grep API_KEY

# Check inside container
docker exec production-backend env | grep API_KEY
```

**Solutions:**

1. **Set API keys in .env:**
   ```bash
   nano .env
   # Add:
   OPENAI_API_KEY=sk-...
   ANTHROPIC_API_KEY=sk-ant-...
   ```

2. **Restart services to reload environment:**
   ```bash
   docker-compose down
   docker-compose up -d
   ```

3. **Verify API key is valid:**
   ```bash
   # Test OpenAI key
   curl https://api.openai.com/v1/models \
     -H "Authorization: Bearer $OPENAI_API_KEY"
   
   # Test Anthropic key
   curl https://api.anthropic.com/v1/messages \
     -H "x-api-key: $ANTHROPIC_API_KEY" \
     -H "anthropic-version: 2023-06-01" \
     -H "content-type: application/json" \
     -d '{"model":"claude-3-sonnet-20240229","messages":[{"role":"user","content":"Hello"}],"max_tokens":10}'
   ```

### Symptom: API rate limit exceeded

**Error message:**
```
Rate limit exceeded or insufficient credits
```

**Solutions:**
- Wait and try again later
- Upgrade your API plan
- Switch to a different LLM provider
- Implement request throttling

## Authentication Issues

### Symptom: 401 Unauthorized errors

**Check AUTH_TOKEN:**
```bash
# Get token from .env
grep AUTH_TOKEN .env

# Verify it matches in the backend
docker exec production-backend env | grep AUTH_TOKEN
```

**Test with correct token:**
```bash
AUTH_TOKEN=$(grep AUTH_TOKEN .env | cut -d '=' -f2)

curl -X POST http://localhost/api/production/chat \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $AUTH_TOKEN" \
  -d '{"message":"test","model":"chatgpt"}'
```

**Solution: Regenerate AUTH_TOKEN**
```bash
# Generate new token
openssl rand -hex 32

# Update .env
nano .env
# Set: AUTH_TOKEN=<new-token>

# Restart services
docker-compose restart
```

## Performance Problems

### Symptom: Slow response times

**Check system resources:**
```bash
# Container stats
docker stats

# System resources
free -h
df -h
top
```

**Solutions:**

1. **Increase resource limits** in `docker-compose.yml`:
   ```yaml
   services:
     production-backend:
       deploy:
         resources:
           limits:
             cpus: '4.0'
             memory: 4G
   ```

2. **Add more backend replicas:**
   ```bash
   # Scale backend
   docker-compose up -d --scale production-backend=3
   ```

3. **Check database performance:**
   ```bash
   # Check database size
   du -sh production-agent/backend/data/*.db
   
   # Vacuum database
   docker exec production-backend sqlite3 /app/data/memory.db "VACUUM;"
   ```

### Symptom: High memory usage

**Check which container is using memory:**
```bash
docker stats --no-stream
```

**Solutions:**

1. **Restart containers:**
   ```bash
   docker-compose restart
   ```

2. **Set memory limits:**
   ```yaml
   deploy:
     resources:
       limits:
         memory: 2G
   ```

3. **Enable swap:**
   ```bash
   sudo swapon --show
   # If no swap, create one:
   sudo fallocate -l 4G /swapfile
   sudo chmod 600 /swapfile
   sudo mkswap /swapfile
   sudo swapon /swapfile
   ```

## Network Issues

### Symptom: Services can't communicate

**Check Docker network:**
```bash
docker network ls
docker network inspect metamcp_metamcp-network
```

**Test connectivity:**
```bash
# From backend to gateway
docker exec production-backend curl http://mcp-gateway:8080

# From gateway to backend
docker exec mcp-gateway curl http://production-backend:8000/health
```

**Solution: Recreate network**
```bash
docker-compose down
docker network prune
docker-compose up -d
```

### Symptom: Can't access services from host

**Check if containers are running:**
```bash
docker-compose ps
```

**Check port bindings:**
```bash
docker port nginx-proxy
```

**Test from host:**
```bash
curl http://localhost/health
curl http://localhost:80/health
```

**Solution: Check firewall:**
```bash
# Allow ports
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw reload
```

## Database Errors

### Symptom: "Database is locked"

**Cause:** Multiple processes trying to write to SQLite simultaneously

**Solutions:**

1. **Use separate databases for replicas** (already configured):
   ```yaml
   production-backend:
     volumes:
       - ./production-agent/backend/data:/app/data
   
   production-backend-replica:
     volumes:
       - ./production-agent/backend/data2:/app/data
   ```

2. **Restart services:**
   ```bash
   docker-compose restart production-backend production-backend-replica
   ```

3. **Clear lock file:**
   ```bash
   rm production-agent/backend/data/*.db-shm
   rm production-agent/backend/data/*.db-wal
   ```

### Symptom: Corrupted database

**Backup and rebuild:**
```bash
# Backup
cp production-agent/backend/data/memory.db production-agent/backend/data/memory.db.backup

# Try to repair
docker exec production-backend sqlite3 /app/data/memory.db ".dump" | \
  docker exec -i production-backend sqlite3 /app/data/memory_new.db

# Replace
mv production-agent/backend/data/memory.db production-agent/backend/data/memory.db.old
mv production-agent/backend/data/memory_new.db production-agent/backend/data/memory.db
```

## SSL/TLS Issues

### Symptom: Certificate errors

**Check certificate:**
```bash
openssl x509 -in nginx/ssl/cert.pem -text -noout
openssl x509 -in nginx/ssl/cert.pem -noout -dates
```

**Verify certificate chain:**
```bash
openssl s_client -connect localhost:443 -servername your-domain.com
```

**Solutions:**

1. **Renew Let's Encrypt certificate:**
   ```bash
   sudo certbot renew
   sudo cp /etc/letsencrypt/live/your-domain.com/fullchain.pem nginx/ssl/cert.pem
   sudo cp /etc/letsencrypt/live/your-domain.com/privkey.pem nginx/ssl/key.pem
   docker-compose restart nginx-proxy
   ```

2. **Generate new self-signed certificate:**
   ```bash
   openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
     -keyout nginx/ssl/key.pem \
     -out nginx/ssl/cert.pem
   ```

## Container Issues

### Symptom: Container keeps restarting

**Check restart policy:**
```bash
docker inspect production-backend | grep -A 5 RestartPolicy
```

**Check logs for errors:**
```bash
docker-compose logs --tail=100 production-backend
```

**Solutions:**

1. **Fix the underlying issue** (check logs)
2. **Remove restart policy temporarily:**
   ```yaml
   services:
     production-backend:
       restart: "no"  # Instead of unless-stopped
   ```

### Symptom: Health check failing

**Check health status:**
```bash
docker-compose ps
docker inspect production-backend | grep -A 20 Health
```

**Test health endpoint manually:**
```bash
docker exec production-backend curl http://localhost:8000/health
```

**Solutions:**

1. **Increase health check timeout:**
   ```yaml
   healthcheck:
     test: ["CMD-SHELL", "curl -f http://localhost:8000/health || exit 1"]
     interval: 30s
     timeout: 10s
     retries: 5
     start_period: 60s  # Increase this
   ```

2. **Disable health check temporarily:**
   ```yaml
   healthcheck:
     disable: true
   ```

## Getting More Help

### Collect diagnostic information:

```bash
# System info
uname -a
docker --version
docker-compose --version

# Service status
docker-compose ps

# Recent logs
docker-compose logs --tail=100 > metamcp-logs.txt

# Container inspection
docker inspect production-backend > backend-inspect.txt

# Network info
docker network inspect metamcp_metamcp-network > network-info.txt
```

### Where to get help:

- GitHub Issues: Report bugs and request features
- GitHub Discussions: Ask questions
- Documentation: README.md, DEPLOYMENT.md
- Logs: Always check logs first

### Providing useful bug reports:

Include:
1. What you were trying to do
2. What happened instead
3. Relevant logs
4. System information
5. Steps to reproduce

---

**Still having issues?** Open a GitHub issue with your diagnostic information.
