# Troubleshooting Guide

Common issues and solutions for the AeroTwin AI platform.

---

## Table of Contents

- [Quick Check](#quick-check)
- [Backend Issues](#backend-issues)
- [Frontend Issues](#frontend-issues)
- [Database Issues](#database-issues)
- [Docker Issues](#docker-issues)
- [Drone Connectivity](#drone-connectivity)
- [AI Agent Issues](#ai-agent-issues)
- [Vision AI Issues](#vision-ai-issues)
- [Deployment Issues](#deployment-issues)
- [Performance Issues](#performance-issues)
- [Security Issues](#security-issues)
- [Still Need Help?](#still-need-help)

---

## Quick Check

Before diving into specific issues, run these checks:

```bash
# 1. Check all running containers
docker compose ps

# 2. Check service health
curl http://localhost:8000/health

# 3. Check API docs
curl http://localhost:8000/docs

# 4. Check frontend
curl http://localhost:3000

# 5. Check logs
docker compose logs -f api
docker compose logs -f frontend
```

---

## Backend Issues

### API server won't start

**Symptom**: `uvicorn` fails to start.

**Solutions**:
1. Check `.env` file exists: `cp .env.example .env`
2. Ensure `DATABASE_URL` is correct
3. Check database is running: `docker compose ps postgres`
4. Verify migrations: `alembic upgrade head`

### Auth token expired

**Symptom**: API returns `401 Unauthorized`.

**Solution**: Re-authenticate:
```bash
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@aerotwin.ai","password":"AeroTwin@2026!"}'
```

### Port already in use

**Symptom**: `Error: address already in use`.

**Solution**: Use a different port:
```bash
# For API
uvicorn app.main:app --reload --port 8001

# For Frontend
npm run dev -- -p 3001
```

---

## Frontend Issues

### Blank page on load

**Symptom**: Page loads but shows nothing.

**Solutions**:
1. Check browser console for errors (F12)
2. Ensure `NEXT_PUBLIC_API_URL` is set in `.env.local`
3. Hard refresh: `Ctrl+F5` or `Cmd+Shift+R`
4. Clear Next.js cache: `rm -rf .next`

### API calls fail

**Symptom**: "Network Error" in browser console.

**Solutions**:
1. Check backend is running: `curl http://localhost:8000/health`
2. Ensure CORS is configured in backend
3. Check `NEXT_PUBLIC_API_URL` in `.env.local`

### Demo mode not working

**Symptom**: Login screen shows, but demo login doesn't work.

**Solutions**:
1. Ensure `NEXT_PUBLIC_DEMO_MODE=true` in `.env.local`
2. Check browser console for errors
3. Clear localStorage: browser dev tools → Application → Clear Storage

---

## Database Issues

### Connection refused

**Symptom**: `psycopg2.OperationalError: connection refused`.

**Solutions**:
1. Start PostgreSQL: `docker compose up -d postgres`
2. Check `DATABASE_URL` in `.env` file
3. Verify PostgreSQL is accepting connections on the port

### Migrations fail

**Symptom**: `alembic upgrade head` reports errors.

**Solutions**:
1. Check database connection
2. Review migration files in `alembic/`
3. Roll back and retry: `alembic downgrade -1` then `alembic upgrade head`

### Slow query performance

**Symptom**: API responses are slow (>1s).

**Solutions**:
1. Check database indexes
2. Run `ANALYZE` on tables
3. Optimize queries with `EXPLAIN ANALYZE`
4. Consider read replicas for read-heavy workloads

---

## Docker Issues

### Container keeps restarting

```bash
# Check logs
docker compose logs --tail=100 api
```

Common causes:
- Missing `.env` file
- Port conflict
- Insufficient memory (increase Docker memory allocation)

### Out of memory

**Symptom**: `OOMKilled` in container status.

**Solution**:
```bash
# Increase Docker Desktop memory to 8GB+
# Or limit resource consumption
docker compose up --scale worker=2
```

### Build fails

**Symptom**: `ERROR: Build failed`.

**Solutions**:
1. Check Dockerfile syntax
2. Verify `requirements.txt` (backend) and `package.json` (frontend)
3. Clean build: `docker compose build --no-cache`

---

## Drone Connectivity

### Can't connect to drone

**Symptom**: `MAVSDK: No heartbeat detected`.

**Solutions**:
1. Check connection string: `udp://:14540` or `serial:///dev/ttyUSB0`
2. Ensure drone firmware is updated
3. Check firewall settings
4. Verify MAVSDK is installed: `pip show mavsdk`

### Telemetry not streaming

**Symptom**: No telemetry data in `/ws/telemetry/{drone_id}`.

**Solutions**:
1. Verify WebSocket connection in browser dev tools
2. Check backend logs for telemetry errors
3. Ensure Redis is running for pub/sub

---

## AI Agent Issues

### Agent workflow fails

**Symptom**: `/api/v1/agent/workflow` returns error.

**Solutions**:
1. Check Google ADK version: `pip show google-adk`
2. Verify `GOOGLE_API_KEY` in environment
3. Check agent logs: `docker compose logs agent`
4. Verify model registry has required models

### Gemini API errors

**Symptom**: `429 Too Many Requests` or `403 Forbidden`.

**Solutions**:
1. Check API key is valid
2. Upgrade to higher-tier quota
3. Implement exponential backoff
4. Check [Google Cloud Console](https://console.cloud.google.com/) for quotas

### Vision AI returns no defects

**Symptom**: Inspection finds zero defects on known-bad imagery.

**Solutions**:
1. Check YOLO model is loaded
2. Verify image format (JPEG/PNG)
3. Check confidence threshold (default: 0.5)
4. Review model registry: `GET /api/v1/vision/models`

---

## Deployment Issues

### Terraform init fails

```bash
terraform init -backend-config="bucket=my-tf-state" 
```

Ensure:
1. GCP credentials are configured: `gcloud auth application-default login`
2. Storage bucket exists and is accessible
3. `project_id` variable is set

### Helm install fails

```bash
helm install --debug --dry-run
```

Check:
1. Kubernetes cluster is accessible
2. Namespace exists
3. Values file is valid YAML

### Cloud Run deployment fails

**Symptom**: `PERMISSION_DENIED: Service accounts must have `run.deployers`.

**Solution**: Grant IAM role:
```bash
gcloud projects add-iam-policy-binding YOUR_PROJECT_ID \
  --member="user:YOUR_EMAIL" \
  --role="roles/run.admin"
```

---

## Performance Issues

### Slow API responses

| Metric | Good | Poor |
|--------|------|------|
| p50 latency | < 15ms | > 100ms |
| p95 latency | < 100ms | > 500ms |
| WebSocket latency | < 50ms | > 200ms |

**Optimization checklist**:
- [ ] Enable database connection pooling
- [ ] Add Redis caching for hot queries
- [ ] Use async database drivers
- [ ] Enable gzip compression
- [ ] Use CDN for static assets
- [ ] Profile with `py-spy` or `pyinstrument`

### High memory usage

```bash
# Check container resource usage
docker stats

# Profile Python memory
pip install memray
memray run -m uvicorn app.main:app
```

---

## Security Issues

### Rate limiting triggered

**Symptom**: `429 Too Many Requests`.

**Solution**: This is expected behavior. Wait 60 seconds for reset, or increase rate limits for trusted IPs.

### Session hijacked

**Symptom**: Unauthorized access to user session.

**Immediate actions**:
1. Revoke all tokens: `DELETE /api/v1/auth/tokens/revoke-all`
2. Force password reset for affected users
3. Review audit logs: `GET /api/v1/audit/logs`

### Secret exposure

**Symptom**: API key or secret found in logs or code.

**Immediate actions**:
1. Rotate the exposed secret
2. Remove from version control: `git reset HEAD~ && git push --force`
3. Check audit logs for unauthorized access
4. Scan with: `gitleaks detect --source .`

---

## Still Need Help?

### Community Support

- **GitHub Issues**: [github.com/siddhant19saraf-spec/AeroTwin-AI/issues](https://github.com/siddhant19saraf-spec/AeroTwin-AI/issues)
- **Discussions**: [github.com/siddhant19saraf-spec/AeroTwin-AI/discussions](https://github.com/siddhant19saraf-spec/AeroTwin-AI/discussions)

### Professional Support

- **Email**: support@aerotwin.ai
- **Slack**: [AeroTwin Community](https://aerotwin-community.slack.com/join/shared_cHJhM2FkdW5jZQEVkpWmN7#/)

### When Reporting Issues

Include this information:

```
**Describe the bug**
Clear description

**To reproduce**
1. Step 1
2. Step 2
3. See error

**Expected behavior**
What should happen

**Actual behavior**
What actually happens

**Environment**
- Version: (check `git log --oneline -1`)
- OS: [e.g., Ubuntu 22.04, macOS 14.0, Windows 11]
- Browser: [e.g., Chrome 121, Firefox 122]
- Deployment: [Docker / Local / GCP / Kubernetes]

**Logs**
```
Paste relevant logs here
```
```
