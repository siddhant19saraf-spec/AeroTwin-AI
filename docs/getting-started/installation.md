# Installation Guide

## Prerequisites

| Requirement | Version | Check Command |
|------------|---------|---------------|
| Python | 3.12+ | `python --version` |
| Node.js | 20+ | `node --version` |
| Docker | 24+ | `docker --version` |
| Docker Compose | 2.24+ | `docker compose version` |
| PostgreSQL | 15+ | `psql --version` |
| Redis | 7+ | `redis-cli --version` |

## Option 1: Docker (Recommended)

### 1. Clone the Repository

```bash
git clone https://github.com/aerotwin/aerotwin
cd aerotwin
```

### 2. Start All Services

```bash
# Full stack (postgres, redis, api, worker, frontend)
docker compose -f infrastructure/docker/docker-compose.yml up --build

# With monitoring (Prometheus + Grafana)
docker compose -f infrastructure/docker/docker-compose.yml \
  -f infrastructure/docker/docker-compose.monitoring.yml up
```

### 3. Run Database Migrations

```bash
docker compose -f infrastructure/docker/docker-compose.yml exec api alembic upgrade head
```

### 4. Access the Application

- **Frontend**: http://localhost:3000
- **API**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs
- **Prometheus**: http://localhost:9090 (with monitoring stack)
- **Grafana**: http://localhost:3001 (admin/aerotwin, with monitoring stack)

**Login**: `admin@aerotwin.ai` / `AeroTwin@2026!`

## Option 2: Local Development

### 1. Clone and Install

```bash
git clone https://github.com/aerotwin/aerotwin
cd aerotwin

# Backend
cd backend
python -m venv .venv
.venv\Scripts\activate  # Windows
# source .venv/bin/activate  # macOS/Linux
pip install -r requirements.txt

# Frontend
cd ../frontend
npm install
cd ..
```

### 2. Start Infrastructure

```bash
docker compose -f infrastructure/docker/docker-compose.yml up -d postgres redis
```

### 3. Configure Environment

```bash
# The backend reads .env from the backend/ directory
cp .env.example backend/.env
# Edit backend/.env with your settings (defaults work for local dev)
```

### 4. Run Migrations

```bash
cd backend
alembic upgrade head
```

### 5. Seed a Demo Admin (Optional)

```bash
cd backend
python scripts/create_admin.py   # admin@aerotwin.ai / AeroTwin@2026!
```

### 6. Start Development Servers

```bash
# Terminal 1: Backend (from backend/)
uvicorn app.main:app --reload --port 8000

# Terminal 2: Frontend (from frontend/)
npm run dev

# Terminal 3: Worker (optional, for background tasks)
cd backend
celery -A app.workers.celery_app worker --loglevel=info
```

## Option 3: Production Deployment

See [Deployment Guide](../deployment/deployment-guide.md) for GCP deployment.

### Quick Production with Docker Compose

```bash
docker compose -f infrastructure/docker/docker-compose.yml \
  -f infrastructure/docker/docker-compose.prod.yml up -d
```

## Post-Installation Verification

```bash
# Health check
curl http://localhost:8000/api/v1/health/live
# > {"status":"alive"}

# Ready check
curl http://localhost:8000/api/v1/health/ready
# > {"status":"ready","database":"connected","redis":"connected"}

# List towers
curl http://localhost:8000/api/v1/towers
# > {"data":[...], "pagination":{...}}
```

## Troubleshooting

| Symptom | Solution |
|---------|----------|
| `port already in use` | Change port in `.env` or stop conflicting service |
| `database connection refused` | Ensure PostgreSQL is running: `docker compose ps` |
| `redis connection refused` | Ensure Redis is running: `docker compose ps` |
| `alembic: command not found` | Activate virtual environment or run `pip install -r requirements.txt` |
| `npm: command not found` | Install Node.js 20+ from https://nodejs.org |
| Frontend can't reach API | Check `NEXT_PUBLIC_API_URL` in `.env.local` |
