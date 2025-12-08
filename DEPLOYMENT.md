# Production Deployment Guide

This guide covers deploying metaMCP to various production environments.

## Table of Contents

- [Prerequisites](#prerequisites)
- [Pre-Deployment Checklist](#pre-deployment-checklist)
- [Deployment Options](#deployment-options)
  - [Docker Compose (Single Server)](#docker-compose-single-server)
  - [Kubernetes](#kubernetes)
  - [Cloud Platforms](#cloud-platforms)
- [SSL/TLS Configuration](#ssltls-configuration)
- [Monitoring & Logging](#monitoring--logging)
- [Backup & Recovery](#backup--recovery)
- [Scaling](#scaling)

## Prerequisites

- **Server Requirements**:
  - 4+ CPU cores
  - 8GB+ RAM
  - 50GB+ disk space
  - Ubuntu 20.04+ or similar Linux distribution
  
- **Software**:
  - Docker 20.10+
  - Docker Compose 2.0+
  - (Optional) Kubernetes 1.20+
  
- **Network**:
  - Ports 80, 443 open for HTTP/HTTPS
  - Domain name pointed to your server IP
  
- **API Keys**:
  - At least one LLM provider (OpenAI, Anthropic, or Z.AI)
  - GitHub token (optional, for GitHub MCP features)

## Pre-Deployment Checklist

### 1. Environment Configuration

```bash
# Copy and configure environment file
cp .env.example .env
nano .env
```

Ensure all required values are set:

- [ ] `OPENAI_API_KEY` or `ANTHROPIC_API_KEY` or `ZAI_API_KEY`
- [ ] `AUTH_TOKEN` (use strong random value)
- [ ] `GITHUB_TOKEN` (if using GitHub features)

### 2. Security Hardening

```bash
# Generate secure auth token
openssl rand -hex 32

# Update in .env file
AUTH_TOKEN=<generated-token>

# Restrict file permissions
chmod 600 .env
chmod 600 production-agent/backend/.env
chmod 600 fullstack-llm-app/.env
chmod 600 langgraph-multi-llm-app/backend/.env
```

### 3. SSL Certificates

Option A: Let's Encrypt (Recommended)

```bash
# Install certbot
sudo apt-get update
sudo apt-get install certbot

# Obtain certificate
sudo certbot certonly --standalone -d your-domain.com

# Copy certificates
sudo cp /etc/letsencrypt/live/your-domain.com/fullchain.pem nginx/ssl/cert.pem
sudo cp /etc/letsencrypt/live/your-domain.com/privkey.pem nginx/ssl/key.pem
```

Option B: Self-Signed (Development Only)

```bash
# Generate self-signed certificate
openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
  -keyout nginx/ssl/key.pem \
  -out nginx/ssl/cert.pem
```

### 4. Firewall Configuration

```bash
# Allow HTTP and HTTPS
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp

# Enable firewall
sudo ufw enable
```

## Deployment Options

### Docker Compose (Single Server)

Best for: Small to medium deployments, single-server setups

#### Step 1: Run Setup

```bash
make setup
```

#### Step 2: Configure Services

Edit `.env` and service-specific `.env` files with your credentials.

#### Step 3: Deploy

```bash
# Standard deployment
make start

# Or production deployment with validation
make deploy
```

#### Step 4: Verify

```bash
# Check service health
make health

# View logs
make logs-f

# Check running containers
make ps
```

#### Step 5: Enable HTTPS

After obtaining SSL certificates:

1. Edit `nginx/nginx.conf`
2. Uncomment the HTTPS server block
3. Update `server_name` with your domain
4. Restart nginx:

```bash
docker-compose restart nginx-proxy
```

### Kubernetes

Best for: Large-scale deployments, high availability

#### Step 1: Create Namespace

```bash
kubectl create namespace metamcp
```

#### Step 2: Create Secrets

```bash
# Create API key secret
kubectl create secret generic metamcp-api-keys \
  --from-literal=openai-key=$OPENAI_API_KEY \
  --from-literal=anthropic-key=$ANTHROPIC_API_KEY \
  --from-literal=zai-key=$ZAI_API_KEY \
  --from-literal=auth-token=$AUTH_TOKEN \
  -n metamcp

# Create TLS secret
kubectl create secret tls metamcp-tls \
  --cert=nginx/ssl/cert.pem \
  --key=nginx/ssl/key.pem \
  -n metamcp
```

#### Step 3: Deploy Kubernetes Manifests

```bash
# Create deployment manifests (example)
cat > k8s/deployment.yaml << EOF
apiVersion: apps/v1
kind: Deployment
metadata:
  name: production-backend
  namespace: metamcp
spec:
  replicas: 3
  selector:
    matchLabels:
      app: production-backend
  template:
    metadata:
      labels:
        app: production-backend
    spec:
      containers:
      - name: backend
        image: ghcr.io/your-org/metamcp-production-backend:latest
        ports:
        - containerPort: 8000
        env:
        - name: OPENAI_API_KEY
          valueFrom:
            secretKeyRef:
              name: metamcp-api-keys
              key: openai-key
        - name: AUTH_TOKEN
          valueFrom:
            secretKeyRef:
              name: metamcp-api-keys
              key: auth-token
        livenessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 30
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 5
          periodSeconds: 5
EOF

kubectl apply -f k8s/
```

#### Step 4: Create Service and Ingress

```yaml
# k8s/service.yaml
apiVersion: v1
kind: Service
metadata:
  name: nginx-proxy
  namespace: metamcp
spec:
  type: LoadBalancer
  ports:
  - port: 80
    targetPort: 80
    name: http
  - port: 443
    targetPort: 443
    name: https
  selector:
    app: nginx-proxy
```

### Cloud Platforms

#### AWS (ECS + Fargate)

```bash
# Build and push images to ECR
aws ecr get-login-password --region us-east-1 | \
  docker login --username AWS --password-stdin <account-id>.dkr.ecr.us-east-1.amazonaws.com

docker-compose build
docker tag production-backend:latest <account-id>.dkr.ecr.us-east-1.amazonaws.com/metamcp-backend:latest
docker push <account-id>.dkr.ecr.us-east-1.amazonaws.com/metamcp-backend:latest

# Create ECS task definition and service
aws ecs create-cluster --cluster-name metamcp-cluster
# ... configure task definitions and services
```

#### Google Cloud (Cloud Run)

```bash
# Build and push to Google Container Registry
gcloud builds submit --tag gcr.io/PROJECT-ID/production-backend ./production-agent/backend

# Deploy to Cloud Run
gcloud run deploy production-backend \
  --image gcr.io/PROJECT-ID/production-backend \
  --platform managed \
  --region us-central1 \
  --allow-unauthenticated \
  --set-env-vars OPENAI_API_KEY=$OPENAI_API_KEY,AUTH_TOKEN=$AUTH_TOKEN
```

#### Azure (Container Instances)

```bash
# Create resource group
az group create --name metamcp-rg --location eastus

# Create container registry
az acr create --resource-group metamcp-rg --name metamcpregistry --sku Basic

# Build and push images
az acr build --registry metamcpregistry --image production-backend:latest ./production-agent/backend

# Deploy container instances
az container create \
  --resource-group metamcp-rg \
  --name production-backend \
  --image metamcpregistry.azurecr.io/production-backend:latest \
  --dns-name-label metamcp-backend \
  --ports 8000
```

## SSL/TLS Configuration

### Automatic Certificate Renewal

Create a cron job for Let's Encrypt renewal:

```bash
# Edit crontab
crontab -e

# Add renewal job (runs daily at 2am)
0 2 * * * certbot renew --quiet && docker-compose restart nginx-proxy
```

### Certificate Verification

```bash
# Test SSL configuration
openssl s_client -connect your-domain.com:443 -servername your-domain.com

# Check expiration
openssl x509 -in nginx/ssl/cert.pem -noout -dates
```

## Monitoring & Logging

### Centralized Logging

Add logging driver to `docker-compose.yml`:

```yaml
services:
  production-backend:
    logging:
      driver: "json-file"
      options:
        max-size: "10m"
        max-file: "3"
```

### Prometheus Metrics

Add Prometheus exporters for monitoring:

```yaml
# docker-compose.yml
services:
  prometheus:
    image: prom/prometheus
    ports:
      - "9090:9090"
    volumes:
      - ./prometheus.yml:/etc/prometheus/prometheus.yml
```

### Grafana Dashboard

```yaml
# docker-compose.yml
services:
  grafana:
    image: grafana/grafana
    ports:
      - "3000:3000"
    environment:
      - GF_SECURITY_ADMIN_PASSWORD=admin
```

## Backup & Recovery

### Database Backup

```bash
# Create backup script
cat > scripts/backup.sh << 'EOF'
#!/bin/bash
BACKUP_DIR=/backups
DATE=$(date +%Y%m%d_%H%M%S)

# Backup SQLite databases
docker exec production-backend \
  sqlite3 /app/data/memory.db ".backup /app/data/backup_$DATE.db"

# Copy to host
docker cp production-backend:/app/data/backup_$DATE.db $BACKUP_DIR/

# Keep only last 7 days
find $BACKUP_DIR -name "backup_*.db" -mtime +7 -delete
EOF

chmod +x scripts/backup.sh

# Schedule daily backups
crontab -e
# Add: 0 3 * * * /path/to/scripts/backup.sh
```

### Recovery

```bash
# Restore from backup
docker cp /backups/backup_20231208_030000.db production-backend:/app/data/memory.db
docker-compose restart production-backend
```

## Scaling

### Horizontal Scaling

Add more backend replicas in `docker-compose.yml`:

```yaml
services:
  production-backend-3:
    build: ./production-agent/backend
    # ... same configuration as other backends
```

Update nginx upstream:

```nginx
upstream production_backend {
    least_conn;
    server production-backend:8000;
    server production-backend-replica:8000;
    server production-backend-3:8000;
}
```

### Load Testing

```bash
# Install Apache Bench
sudo apt-get install apache2-utils

# Test endpoint
ab -n 1000 -c 10 http://localhost/api/production/health

# Install and use k6 for advanced testing
docker run -i loadimpact/k6 run - < load-test.js
```

## Troubleshooting

### Services Not Starting

```bash
# Check logs
docker-compose logs

# Rebuild images
docker-compose build --no-cache

# Check disk space
df -h

# Check memory
free -h
```

### High Memory Usage

```bash
# Check container stats
docker stats

# Restart specific service
docker-compose restart production-backend

# Clear Docker cache
docker system prune -a
```

### Certificate Issues

```bash
# Verify certificate
openssl x509 -in nginx/ssl/cert.pem -text -noout

# Test SSL handshake
openssl s_client -connect localhost:443
```

## Post-Deployment

### 1. Set Up Monitoring

- Configure uptime monitoring (UptimeRobot, Pingdom)
- Set up alerts for service failures
- Monitor resource usage

### 2. Security Audit

```bash
# Run security scan
docker scan production-backend:latest

# Check for vulnerabilities
trivy image production-backend:latest
```

### 3. Performance Optimization

- Enable caching
- Optimize database queries
- Configure CDN for static assets

### 4. Documentation

- Document custom configurations
- Create runbooks for common issues
- Update team on deployment procedures

---

For additional help, refer to the main [README.md](README.md) or open an issue on GitHub.
