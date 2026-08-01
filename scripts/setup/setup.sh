#!/bin/bash
# AeroTwin AI — Quick Setup Script
# Usage: curl -fsSL https://raw.githubusercontent.com/aerotwin/aerotwin/main/scripts/setup/setup.sh | bash

set -euo pipefail

echo "=========================================="
echo "  AeroTwin AI — Quick Setup"
echo "=========================================="
echo ""

# Check prerequisites
command -v git >/dev/null 2>&1 || { echo "Error: git is required"; exit 1; }
command -v docker >/dev/null 2>&1 || { echo "Error: Docker is required"; exit 1; }
command -v python3 >/dev/null 2>&1 || { echo "Error: Python 3 is required"; exit 1; }

echo "[1/4] Cloning repository..."
git clone https://github.com/aerotwin/aerotwin.git
cd aerotwin

echo "[2/4] Starting infrastructure..."
docker compose -f infrastructure/docker/docker-compose.yml up -d postgres redis

echo "[3/4] Setting up Python environment..."
python3 -m venv .venv
source .venv/bin/activate
pip install -q -r requirements.txt

echo "[4/4] Running database migrations..."
cp .env.example .env
alembic upgrade head

echo ""
echo "=========================================="
echo "  Setup complete!"
echo ""
echo "  Start the API:"
echo "    cd aerotwin"
echo "    source .venv/bin/activate"
echo "    uvicorn app.main:app --reload --port 8000"
echo ""
echo "  Start the frontend (separate terminal):"
echo "    cd aerotwin/frontend"
echo "    npm install"
echo "    npm run dev"
echo ""
echo "  Open: http://localhost:3000"
echo "  Login: admin@aerotwin.ai / admin123"
echo "=========================================="
