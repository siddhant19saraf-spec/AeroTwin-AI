# Developer Setup Runbook

## Prerequisites

- Git
- Docker Desktop
- Python 3.12+
- Node.js 20+
- uv (Python package manager)
- VSCode (recommended)

## First-Time Setup

```bash
# 1. Clone the repository
git clone <repo-url>
cd aerotwin-ai

# 2. Copy environment variables
cp .env.example .env

# 3. Start infrastructure
docker compose -f infrastructure/docker/docker-compose.yml up -d postgres redis

# 4. Set up backend
cd backend
uv sync
uv run alembic upgrade head
uv run python -m scripts.seed_data

# 5. Set up frontend
cd frontend
npm install

# 6. Start development servers
# Terminal 1: Backend
cd backend && uv run uvicorn app.main:app --reload

# Terminal 2: Frontend
cd frontend && npm run dev
```

## Verify Installation

```bash
# Backend health check
curl http://localhost:8000/api/v1/health/live
# Expected: {"status": "ok", "version": "0.1.0", ...}

# Frontend
open http://localhost:3000
```

## Common Tasks

### Create a database migration
```bash
cd backend
uv run alembic revision --autogenerate -m "description"
uv run alembic upgrade head
```

### Run backend tests
```bash
cd backend
uv run pytest -v
```

### Run frontend tests
```bash
cd frontend
npm run test:run
```

### Add a shadcn/ui component
```bash
cd frontend
npx shadcn@latest add button
```
