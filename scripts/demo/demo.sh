#!/bin/bash
# AeroTwin AI — One-Command Demo Script
# Starts everything needed for a live demo.
# Prerequisites: Docker, Python 3.12+

set -euo pipefail

echo "=========================================="
echo "  AeroTwin AI — Demo Mode"
echo "=========================================="
echo ""

# Check prerequisites
command -v docker >/dev/null 2>&1 || { echo "Error: Docker is required"; exit 1; }
command -v python3 >/dev/null 2>&1 || { echo "Error: Python 3 is required"; exit 1; }

# Clean up on exit
cleanup() {
    echo ""
    echo "Shutting down..."
    kill $API_PID 2>/dev/null || true
    kill $WORKER_PID 2>/dev/null || true
    kill $FRONTEND_PID 2>/dev/null || true
}
trap cleanup EXIT

echo "[1/5] Starting infrastructure (PostgreSQL + Redis)..."
docker compose -f infrastructure/docker/docker-compose.yml up -d postgres redis
echo "  ✓ Infrastructure running"

echo "[2/5] Setting up Python..."
python3 -m venv .venv-demo 2>/dev/null || true
source .venv-demo/bin/activate 2>/dev/null || source .venv-demo/Scripts/activate 2>/dev/null || true
pip install -q -r requirements.txt
echo "  ✓ Python environment ready"

echo "[3/5] Running database migrations..."
cp .env.example .env 2>/dev/null || true
alembic upgrade head
echo "  ✓ Migrations complete"

echo "[4/5] Starting API server..."
uvicorn app.main:app --host 0.0.0.0 --port 8000 --log-level warning &
API_PID=$!
sleep 3

# Verify API is up
for i in $(seq 1 10); do
    if curl -sf http://localhost:8000/api/v1/health/live > /dev/null 2>&1; then
        echo "  ✓ API running on http://localhost:8000"
        break
    fi
    if [ $i -eq 10 ]; then
        echo "  ✗ API failed to start"
        exit 1
    fi
    sleep 1
done

echo "[5/5] Ready!"
echo ""
echo "=========================================="
echo "  Open in your browser:"
echo "  API:       http://localhost:8000"
echo "  API Docs:  http://localhost:8000/docs"
echo "=========================================="
echo ""
echo "Sample API calls:"
echo ""
echo "  # Health check"
echo "  curl http://localhost:8000/api/v1/health"
echo ""
echo "  # Login"
echo "  curl -X POST http://localhost:8000/api/v1/auth/login \\"
echo "    -H \"Content-Type: application/json\" \\"
echo "    -d '{\"email\":\"admin@aerotwin.ai\",\"password\":\"admin123\"}'"
echo ""
echo "  # List towers"
echo '  curl http://localhost:8000/api/v1/towers?page_size=3'
echo ""
echo "Press Ctrl+C to stop..."
echo ""

# Wait for interrupt
wait
