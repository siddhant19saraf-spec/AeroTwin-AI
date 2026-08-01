# Contributing to AeroTwin AI

Thank you for considering contributing! We welcome contributions of all forms.

## Code of Conduct

We are committed to providing a welcoming, inclusive environment. All participants
must adhere to our [Code of Conduct](CODE_OF_CONDUCT.md).

## How to Contribute

### 1. Reporting Bugs

Open a GitHub issue with:

- **Title**: Clear, descriptive summary
- **Description**: Steps to reproduce, expected behavior, actual behavior
- **Environment**: OS, Python version, Docker version (if applicable)
- **Logs**: Relevant error logs or screenshots

### 2. Suggesting Features

Open a GitHub issue with:

- **Title**: Feature request summary
- **Use case**: What problem does this solve?
- **Proposed solution**: How would you implement it?
- **Alternatives**: What other approaches have you considered?

### 3. Pull Requests

#### Setup

```bash
# Fork and clone
git clone https://github.com/your-username/aerotwin
cd aerotwin
git remote add upstream https://github.com/aerotwin/aerotwin

# Create branch
git checkout -b feature/your-feature-name
```

#### Development

```bash
# Install backend dependencies
pip install -r requirements.txt
pip install -r requirements-dev.txt

# Set up pre-commit hooks
pre-commit install

# Start infrastructure
docker compose -f infrastructure/docker/docker-compose.yml up -d postgres redis

# Run migrations
alembic upgrade head

# Run tests
pytest tests/ --cov=app --cov-fail-under=80
```

#### Commit

Use [Conventional Commits](https://www.conventionalcommits.org/):

```
feat(vision): add thermal image processing
fix(prediction): handle null telemetry gracefully
docs(api): update rate limit documentation
```

#### PR Checklist

Before submitting:

- [ ] Code follows project style (Ruff, MyPy, Prettier)
- [ ] Tests added/updated for new functionality
- [ ] All tests pass: `pytest tests/ --cov=app --cov-fail-under=80`
- [ ] Frontend builds: `cd frontend && npm run build`
- [ ] Documentation updated (if needed)
- [ ] No new lint warnings
- [ ] Commit messages follow conventional commits

#### PR Title Format

```
<type>(<scope>): <description>
```

Examples:
- `feat(vision): add thermal defect detection`
- `fix(prediction): handle NaN in telemetry`
- `docs(readme): add quick start section`

## Development Workflow

1. Pick an issue from the tracker
2. Discuss approach in the issue
3. Implement changes
4. Write/update tests
5. Run CI locally
6. Submit PR
7. Address review feedback
8. Merge after approval

## Project Structure

```
aerotwin/
├── app/                    # Backend (FastAPI)
│   ├── agents/             # ADK agent definitions
│   ├── api/                # Routes
│   ├── core/               # Models, schemas, business logic
│   ├── digital_twin/       # Digital twin engine
│   ├── ml/                 # ML models
│   ├── observability/      # Metrics, tracing, health
│   ├── reliability/        # Circuit breaker, DLQ
│   └── security/           # Auth, RBAC, rate limiter
├── frontend/               # Next.js dashboard
│   ├── src/app/            # Pages
│   ├── src/components/     # Components
│   └── src/lib/            # Hooks, API client
├── tests/                  # Test suite
├── infrastructure/         # Terraform, K8s, Docker
└── docs/                   # Documentation
```

## Getting Help

- **Issues**: GitHub issues for bugs and features
- **Discussions**: GitHub discussions for questions and ideas
- **Documentation**: See [docs/](docs/) for in-depth guides

## Recognition

Contributors will be recognized in:
- GitHub contributors list
- Release notes
- Project README (for significant contributions)
