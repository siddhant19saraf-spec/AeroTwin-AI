# ADR-001: Project Foundation Decisions

**Status:** Accepted
**Date:** 2026-07-25
**Author:** Lead Software Architect

## Context

The AeroTwin AI project required choosing a foundational tech stack and project structure before feature development could begin.

## Decisions

### Decision 1: Next.js App Router over Vite SPA

**Reason:** The Phase 3 tech stack explicitly specifies Next.js. While the Phase 1 architecture recommended Vite + React SPA, Next.js provides built-in server-side rendering, file-based routing, and a mature ecosystem that accelerates dashboard development.

**Trade-off:** Heavier initial setup. Vite would have faster HMR.

### Decision 2: FastAPI over Django/Flask

**Reason:** Async-native, Pydantic integration, auto-generated OpenAPI docs. Best fit for I/O-heavy agent workflows.

### Decision 3: shadcn/ui over MUI

**Reason:** Phase 3 specifies shadcn/ui. Better TypeScript integration, Tailwind-native, smaller bundle size.

### Decision 4: PostgreSQL with PostGIS

**Reason:** Geospatial queries for tower locations and mission waypoints. JSONB for flexible twin state.

### Decision 5: Docker Compose for local dev

**Reason:** Consistent environment across all developers. Matches production containerization strategy.
