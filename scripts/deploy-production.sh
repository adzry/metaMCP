#!/bin/bash

# metaMCP Production Deployment Script
# Deploys the platform to production with optimized settings

set -e

echo "=========================================="
echo "metaMCP Production Deployment"
echo "=========================================="
echo ""

# Check if running in production mode
read -p "Are you sure you want to deploy to PRODUCTION? (yes/no): " confirm
if [ "$confirm" != "yes" ]; then
    echo "Deployment cancelled."
    exit 0
fi

# Validate environment
if [ ! -f .env ]; then
    echo "Error: .env file not found!"
    exit 1
fi

# Check for required API keys
source .env

if [ -z "$OPENAI_API_KEY" ] && [ -z "$ANTHROPIC_API_KEY" ] && [ -z "$ZAI_API_KEY" ]; then
    echo "Error: No API keys configured in .env file!"
    exit 1
fi

# Generate strong auth token if using default
if [ "$AUTH_TOKEN" = "production-secret-token-please-change-me-in-production" ]; then
    echo "Warning: Default AUTH_TOKEN detected. Generating secure token..."
    NEW_TOKEN=$(openssl rand -hex 32)
    sed -i "s/AUTH_TOKEN=.*/AUTH_TOKEN=$NEW_TOKEN/" .env
    echo "New AUTH_TOKEN generated and saved to .env"
fi

echo ""
echo "Building production images..."
docker-compose build --no-cache

echo ""
echo "Starting services in production mode..."
docker-compose up -d

echo ""
echo "Waiting for services to start..."
sleep 15

echo ""
echo "Running health checks..."
for i in {1..10}; do
    if curl -f http://localhost/health > /dev/null 2>&1; then
        echo "✓ Health check passed!"
        break
    fi
    echo "Waiting for services... ($i/10)"
    sleep 3
done

echo ""
echo "=========================================="
echo "Production Deployment Complete!"
echo "=========================================="
echo ""
echo "Your metaMCP platform is now running in production mode."
echo ""
echo "Important Security Notes:"
echo "1. Ensure your .env file is secure and not committed to git"
echo "2. Configure SSL certificates in nginx/ssl/ for HTTPS"
echo "3. Set up firewall rules to restrict access"
echo "4. Regularly update API keys and AUTH_TOKEN"
echo "5. Monitor logs with: docker-compose logs -f"
echo ""
