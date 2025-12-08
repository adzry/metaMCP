#!/bin/bash

# metaMCP Stop Script
# Stops all services

set -e

echo "=========================================="
echo "Stopping metaMCP Platform"
echo "=========================================="
echo ""

docker-compose down

echo ""
echo "All services stopped."
echo ""
