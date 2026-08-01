# Troubleshooting Guide

## Common Issues

### Application Won't Start

**Symptom**: `uvicorn` exits immediately or container crashes

**Checks**:
1. Are PostgreSQL and Redis running? `docker compose ps`
2. Are environment variables set? Check `.env` file
3. Did migrations run? `alembic upgrade head`
4. Check logs: `docker compose logs api`

**Solution**:
```bash
# Verify infrastructure
docker compose -f infrastructure/docker/docker-compose.yml up -d postgres redis

# Check connectivity
docker compose exec postgres pg_isready
docker compose exec redis redis-cli ping

# Re-run migrations
alembic upgrade head

# Start with verbose logging
LOG_LEVEL=DEBUG uvicorn app.main:app --reload --port 8000
```

### Database Connection Errors

**Symptom**: `sqlalchemy.exc.OperationalError: could not connect to server`

**Checks**:
1. Is PostgreSQL running? `docker compose ps postgres`
2. Is the connection string correct? Check `DATABASE_URL` in `.env`
3. Is the database created? `docker compose exec postgres psql -U aerotwin -l`

**Solution**:
```bash
# Reset database
docker compose down postgres
docker compose up -d postgres
sleep 5
alembic upgrade head
```

### Redis Connection Errors

**Symptom**: `redis.exceptions.ConnectionError`

**Checks**:
1. Is Redis running? `docker compose ps redis`
2. Is the URL correct? Check `REDIS_URL` in `.env`

**Solution**:
```bash
docker compose down redis
docker compose up -d redis
```

### Migration Failures

**Symptom**: `alembic.util.exceptions.CommandError` during `upgrade head`

**Checks**:
1. Is the database accessible?
2. Are there conflicting migrations?
3. Check migration history: `alembic history`

**Solution**:
```bash
# View current state
alembic current

# Rollback and retry
alembic downgrade -1
alembic upgrade head

# If all else fails, stamp current
alembic stamp head
alembic upgrade head
```

### API Returns 500 Errors

**Symptom**: Internal server errors with `request_id` in response

**Checks**:
1. Check logs: `docker compose logs api --tail=50`
2. Check database connectivity
3. Check Redis connectivity
4. Look for specific error in log message

**Solution**:
```bash
# Increase log verbosity
LOG_LEVEL=DEBUG uvicorn app.main:app --reload --port 8000
```

### Authentication Failures

**Symptom**: `401 Unauthorized` or `403 Forbidden`

**Checks**:
1. Is the JWT token expired? Tokens expire after 1 hour
2. Is the token in the Authorization header?
3. Does the user have the required role?

**Solution**:
```bash
# Refresh token
curl -X POST http://localhost:8000/api/v1/auth/refresh \
  -H "Content-Type: application/json" \
  -d '{"refresh_token": "your_refresh_token"}'

# Re-login
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email": "admin@aerotwin.ai", "password": "AeroTwin@2026!"}'
```

### Frontend Shows Blank Page

**Symptom**: White screen with console errors

**Checks**:
1. Check browser console for errors
2. Is the API running? `curl http://localhost:8000/api/v1/health`
3. Is `NEXT_PUBLIC_API_URL` correct in `.env.local`?

**Solution**:
```bash
# Check frontend build
cd frontend
npm run build
npm run dev

# Verify API reachable from browser
open http://localhost:8000/api/v1/health
```

### Slow API Responses

**Symptom**: Endpoints taking > 1 second

**Checks**:
1. Check database query performance
2. Check Redis latency
3. Check for slow N+1 queries

**Solution**:
```bash
# Enable SQL query logging
# Set in .env: SQLALCHEMY_ECHO=1

# Check slow queries in PostgreSQL
docker compose exec postgres psql -U aerotwin -c "
SELECT query, calls, total_time, mean_time
FROM pg_stat_statements
ORDER BY mean_time DESC
LIMIT 10;"
```

### Docker Build Failures

**Symptom**: Docker build fails with `ERROR` during layer creation

**Checks**:
1. Is Docker running? `docker info`
2. Is there disk space? `docker system df`
3. Check build logs for specific error

**Solution**:
```bash
# Clean Docker cache
docker builder prune -f
docker system prune -f

# Rebuild
docker compose -f infrastructure/docker/docker-compose.yml build --no-cache
```

### Rate Limiting Errors

**Symptom**: `429 Too Many Requests`

**Checks**:
1. Check `X-RateLimit-Remaining` headers
2. Are you making requests too quickly?
3. Is there a runaway loop?

**Solution**: Wait for the rate limit window to reset (check `X-RateLimit-Reset` header)

### WebSocket Disconnections

**Symptom**: Digital twin stops updating, WebSocket errors in console

**Checks**:
1. Check network connectivity
2. Check if server is overloaded
3. Check WebSocket endpoint URL

**Solution**:
```bash
# Verify WebSocket endpoint
curl -i -N -H "Connection: Upgrade" -H "Upgrade: websocket" \
  -H "Host: localhost:8000" \
  http://localhost:8000/api/v1/ws
```

## Getting Help

If you can't resolve an issue:

1. Check existing GitHub issues: https://github.com/aerotwin/aerotwin/issues
2. Search discussions: https://github.com/aerotwin/aerotwin/discussions
3. Open a new issue with:
   - Steps to reproduce
   - Environment details (OS, versions)
   - Full error logs
   - What you've tried
