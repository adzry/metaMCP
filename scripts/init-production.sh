#!/bin/bash

# metaMCP Production Initialization Script
# One-time setup for production deployment

set -e

echo "=========================================="
echo "metaMCP Production Initialization"
echo "=========================================="
echo ""

# Check if running as root (recommended for production setup)
if [ "$EUID" -ne 0 ]; then 
    echo "Warning: Not running as root. Some operations may require sudo."
    echo ""
fi

# Install dependencies
echo "Installing system dependencies..."
apt-get update -qq
apt-get install -y curl wget git docker.io docker-compose openssl ufw -qq || true

# Create system user for metaMCP
echo "Creating metamcp system user..."
if ! id -u metamcp > /dev/null 2>&1; then
    useradd -r -s /bin/bash -d /opt/metamcp -m metamcp
    usermod -aG docker metamcp
    echo "User 'metamcp' created"
else
    echo "User 'metamcp' already exists"
fi

# Set up directories
echo "Setting up directories..."
mkdir -p /opt/metamcp/{data,logs,backups,ssl}
chown -R metamcp:metamcp /opt/metamcp

# Generate secure tokens
echo "Generating secure tokens..."
AUTH_TOKEN=$(openssl rand -hex 32)
echo "Generated AUTH_TOKEN: $AUTH_TOKEN"
echo ""

# Create production .env file
echo "Creating production environment file..."
cat > .env << EOF
# metaMCP Production Configuration
# Generated on $(date)

# LLM Provider API Keys
# IMPORTANT: Set these before starting services
OPENAI_API_KEY=
ANTHROPIC_API_KEY=
ZAI_API_KEY=

# GitHub Integration
GITHUB_TOKEN=

# Security
AUTH_TOKEN=$AUTH_TOKEN

# Production Settings
ENVIRONMENT=production
LOG_LEVEL=info
EOF

chmod 600 .env
chown metamcp:metamcp .env

echo "Environment file created at .env"
echo ""

# Configure firewall
echo "Configuring firewall..."
ufw --force enable
ufw allow 22/tcp    # SSH
ufw allow 80/tcp    # HTTP
ufw allow 443/tcp   # HTTPS
ufw reload
echo "Firewall configured"
echo ""

# Set up SSL directory
echo "Setting up SSL certificates directory..."
mkdir -p nginx/ssl
chmod 700 nginx/ssl

echo ""
echo "=========================================="
echo "Production Initialization Complete!"
echo "=========================================="
echo ""
echo "Next steps:"
echo ""
echo "1. Edit .env and add your API keys:"
echo "   nano .env"
echo ""
echo "2. Set up SSL certificates:"
echo "   - For Let's Encrypt:"
echo "     sudo certbot certonly --standalone -d your-domain.com"
echo "     sudo cp /etc/letsencrypt/live/your-domain.com/fullchain.pem nginx/ssl/cert.pem"
echo "     sudo cp /etc/letsencrypt/live/your-domain.com/privkey.pem nginx/ssl/key.pem"
echo ""
echo "   - For self-signed (dev only):"
echo "     openssl req -x509 -nodes -days 365 -newkey rsa:2048 \\"
echo "       -keyout nginx/ssl/key.pem -out nginx/ssl/cert.pem"
echo ""
echo "3. Update nginx.conf with your domain name"
echo ""
echo "4. Deploy the platform:"
echo "   ./scripts/deploy-production.sh"
echo ""
echo "5. Set up automatic backups:"
echo "   crontab -e"
echo "   # Add: 0 3 * * * /opt/metamcp/scripts/backup.sh"
echo ""
echo "Your AUTH_TOKEN has been set to:"
echo "$AUTH_TOKEN"
echo ""
echo "Keep this token secure!"
echo ""
