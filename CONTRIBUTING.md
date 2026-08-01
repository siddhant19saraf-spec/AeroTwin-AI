# Aerosight AI — Contribution Guide

> **AeroTwin AI** is now a community open-source project. This document outlines how to contribute.

---

## Table of Contents

- [Code of Conduct](#code-of-conduct)
- [Getting Started](#getting-started)
- [Development Setup](#development-setup)
- [Project Structure](#project-structure)
- [Coding Standards](#coding-standards)
- [Submitting Changes](#submitting-changes)
- [Testing](#testing)
- [Pull Request Process](#pull-request-process)
- [Release Process](#release-process)
- [Issue Labels](#issue-labels)

---

## Code of Conduct

We are committed to creating a welcoming and inclusive environment. By participating in this project, you agree to abide by the [Code of Conduct](CODE_OF_CONDUCT.md).

---

## Getting Started

### Prerequisites

| Tool | Version |
|------|---------|
| Python | 3.12+ |
| Node.js | 20+ |
| Docker | 24+ |
| PostgreSQL | 16+ |
| Redis | 7+ |
| Git | 2.40+ |

### Clone

```bash
git clone https://github.com/siddhant19saraf-spec/AeroTwin-AI.git
cd AeroTwin-AI
```

---

## Development Setup

### Option A: Docker (Recommended)

```bash
# All services (backend, frontend, postgres, redis, monitoring)
docker compose -f infrastructure/docker/docker-compose.yml up --build

# Frontend: http://localhost:3000
# API docs: http://localhost:8000/docs
# Grafana:  http://localhost:3001 (admin/aerotwin)
```

### Option B: Local Development

```bash
# 1. Start dependencies
docker compose -f infrastructure/docker/docker-compose.yml up -d postgres redis

# 2. Backend
cd backend
python -m venv .venv
source .venv/bin/activate  # macOS/Linux
# .\.venv\Scripts\activate  # Windows

pip install -r requirements.txt
alembic upgrade head
python scripts/create_admin.py  # admin@aerotwin.ai / AeroTwin@2026!
uvicorn app.main:app --reload --port 8000

# 3. Frontend
cd ../frontend
npm install
npm run dev
```

Demo credentials: `admin@aerotwin.ai` / `AeroTwin@2026!`

---

## Testing

```bash
# Backend
cd backend
python -m pytest tests/

# Frontend
cd frontend
npx vitest run

# Lint & Type Check
cd backend && ruff check app && mypy app --strict
cd frontend && npx tsc --noEmit && npx next lint
```

---

## Submitting Changes

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/my-feature`
3. Make your changes
4. Commit with conventional commits: `feat:`, `fix:`, `docs:`, etc.
5. Push to your fork
6. Open a Pull Request

### Conventional Commits

- `feat:` - A new feature
- `fix:` - A bug fix
- `docs:` - Documentation only changes
- `style:` - Changes that don't affect the meaning (whitespace, formatting)
- `refactor:` - Code changes that neither fix a bug nor add a feature
- `perf:` - Changes to improve performance
- `test:` - Adding or correcting tests
- `build:` - Changes affecting the build system or external dependencies
- `chore:` - Other changes that don't modify src or test files
- `ci:` - Changes to CI configuration files
- `revert:` - Reverts a previous commit

---

## Pull Request Process

1. Ensure lint and tests pass
2. Update documentation as needed
3. Add tests for new features
4. Follow existing code patterns
5. Request review from maintainers

---

## Release Process

Releases are managed by maintainers using GitHub Releases. Version tags follow [SemVer](https://semver.org/).

---

## Issue Labels

| Label | Description |
|-------|-------------|
| `bug` | Something isn't working |
| `enhancement` | New feature request |
| `documentation` | Documentation improvements |
| `good first issue` | Good for newcomers |
| `help wanted` | Extra attention appreciated |
| `priority: critical` | Must fix now |
| `priority: high` | Fix soon |
| `priority: medium` | Normal priority |
| `priority: low` | Low priority |
| `backend`, `frontend`, `ai` | Component tags |
| `security` | Security-related |

---

## Reporting Issues

- Use the **Bug Report** template for bugs
- Use the **Feature Request** template for new features
- Use the **Documentation** template for doc issues
- For security vulnerabilities, email **security@aerotwin.ai**

---

Thank you for contributing to AeroTwin AI! 🚀
