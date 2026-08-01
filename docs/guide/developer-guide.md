# Developer Guide

## Code Standards

### Python

- **Style**: Ruff (compatible with Black, line length 100)
- **Types**: Strict MyPy — all functions must have type annotations
- **Docstrings**: Google-style docstrings for all public functions
- **Imports**: isorted (3 groups: stdlib → third-party → local, alphabetical)

```python
"""Module-level docstring."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Self

import structlog
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.models import Tower
from app.security.auth import get_current_user

logger = structlog.get_logger(__name__)
```

### TypeScript / React

- **Style**: Prettier (100 char width, single quotes, trailing commas)
- **Types**: Strict TypeScript — no `any`, prefer `unknown` and type guards
- **Components**: Function components with explicit return types
- **Hooks**: Custom hooks for reusable logic, named with `use` prefix

```typescript
interface TowerCardProps {
  tower: Tower;
  onSelect: (id: string) => void;
}

export const TowerCard: React.FC<TowerCardProps> = ({ tower, onSelect }) => {
  const { data: health } = useHealthScore(tower.id);
  return (
    <div onClick={() => onSelect(tower.id)}>
      <h3>{tower.name}</h3>
      <HealthGauge score={health} />
    </div>
  );
};
```

## Branch Strategy

```
main           ─── Production-ready code (protected, requires PR)
  ├── develop  ─── Integration branch (protected)
  │   ├── feature/*  ─── New features (branch from develop)
  │   ├── fix/*      ─── Bug fixes (branch from develop)
  │   └── refactor/* ─── Refactoring (branch from develop)
  └── release/* ─── Release preparation (branch from develop → main)
```

### Workflow

1. Create feature branch from `develop`: `git checkout -b feature/add-drone-api develop`
2. Commit with conventional commits
3. Push and open PR to `develop`
4. CI runs: lint → test → security → build
5. Merge after approval and green CI
6. Release: `develop` → `release/v1.x.x` → `main` (tagged)

## Commit Guidelines

We use **Conventional Commits**:

```
<type>(<scope>): <description>

[optional body]

[optional footer]
```

### Types

| Type | Usage |
|------|-------|
| `feat` | New feature |
| `fix` | Bug fix |
| `docs` | Documentation changes |
| `refactor` | Code restructuring |
| `test` | Adding or fixing tests |
| `perf` | Performance improvement |
| `sec` | Security fix |
| `chore` | Build, CI, dependencies |

### Examples

```
feat(vision): add thermal image defect detection
fix(prediction): handle NaN values in telemetry stream
docs(api): document rate limit headers
sec(auth): rotate JWT signing key weekly
test(digital-twin): add state machine transition tests
```

## Versioning

We follow **Semantic Versioning 2.0.0**: `MAJOR.MINOR.PATCH`

- **MAJOR**: Breaking API changes
- **MINOR**: New features (backward compatible)
- **PATCH**: Bug fixes (backward compatible)

Pre-release: `1.0.0-alpha.1`, `1.0.0-beta.2`, `1.0.0-rc.3`

Releases are tagged in Git: `git tag v1.0.0 && git push --tags`

## Project Structure Guide

### Adding a New API Endpoint

1. Create route file in `app/api/routes/` (e.g., `diagnostics.py`)
2. Define Pydantic schemas in `app/core/schemas/`
3. Add business logic to `app/core/models/` or existing service
4. Register router in `app/api/__init__.py`
5. Add integration test in `tests/integration/`
6. Add OpenAPI schema documentation

```python
# app/api/routes/diagnostics.py
from fastapi import APIRouter, Depends
from app.api.dependencies import get_db, get_current_user
from app.core.schemas.diagnostics import DiagnosticResponse

router = APIRouter(prefix="/diagnostics", tags=["diagnostics"])

@router.get("/{tower_id}", response_model=DiagnosticResponse)
async def get_tower_diagnostics(
    tower_id: UUID,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Run a full diagnostic on a tower and return health assessment."""
    ...
```

### Adding a New ADK Agent

1. Create agent class in `app/agents/` (e.g., `geospatial_agent.py`)
2. Define `@tool` methods with typed Pydantic parameters
3. Register agent with orchestrator in `app/agents/__init__.py`
4. Add tool to the orchestrator's `tools` list
5. Add tests in `tests/unit/`

### Adding a New ML Model

1. Add model script to `app/ml/prediction/` or `app/ml/vision/`
2. Implement `load()` and `predict()` interface
3. Register model in the ensemble
4. Add model versioning in GCS bucket
5. Add validation test in `tests/unit/test_ai_validation.py`

## Coding Conventions

### Python

- Use `async def` for all route handlers and database operations
- Use `from __future__ import annotations` for deferred type evaluation
- Prefer `pydantic.BaseModel` for data validation over raw dicts
- Use `structlog` for all logging (never `print`)
- Use dependency injection for shared resources (DB sessions, auth)
- Handle errors with domain exceptions → HTTP error mapping

### Database

- Use Alembic for all schema migrations
- Use SQLAlchemy 2.0 async session pattern
- All models inherit from `Base` (declarative base)
- Use `UUID` primary keys for all tables
- Include `created_at` and `updated_at` timestamps on all models
- Use composite indexes for common query patterns

### Testing

- Test files mirror source structure (`tests/unit/` ↔ `app/`)
- One test file per source module
- Use pytest fixtures for shared resources
- Mock external services (GCS, weather API) in unit tests
- Integration tests use test database (separate from dev/prod)
- Aim for 80%+ code coverage (enforced in CI)
- Include performance tests for critical paths

### Frontend

- Server components by default, client components only when needed
- Use `useQuery` for all data fetching (no direct fetch in components)
- Handle loading, empty, error states in every component
- Use `ErrorBoundary` at page and component level
- Accessibility: semantic HTML, ARIA labels, keyboard navigation
- Responsive design: mobile-first with Tailwind breakpoints

## Tools

```bash
# Python
pip install -r requirements.txt  # Install dependencies
ruff check app/                   # Lint
ruff format app/                  # Format
mypy app/                         # Type check
pytest tests/ -v                  # Run tests
pytest tests/ --cov=app           # Coverage report

# Frontend
cd frontend
npm ci                  # Install dependencies
npm run dev             # Development server
npm run build           # Production build
npm run lint            # ESLint
npm test                # Run tests

# Database
alembic upgrade head    # Apply migrations
alembic revision --autogenerate -m "description"  # Create migration
alembic downgrade -1    # Rollback one migration

# Docker
docker compose up       # Start full stack
docker compose exec api alembic upgrade head  # Run migrations in container

# Infrastructure
cd infrastructure/terraform/environments/dev
terraform init && terraform apply  # Provision infrastructure
```
