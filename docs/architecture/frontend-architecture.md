# Frontend Architecture

## Overview

The AeroTwin frontend is a **Next.js 15** application using the App Router, TypeScript, and Tailwind CSS. It provides a real-time dashboard with digital twin state visualization, mission planning, analytics, and inspection management.

## Technology Stack

| Technology | Purpose |
|-----------|---------|
| Next.js 15 (App Router) | React framework with SSR/SSG |
| TypeScript 5 | Type-safe development |
| Tailwind CSS 3 | Utility-first styling |
| Recharts 2 | Analytics charts |
| Zustand | Client-side state stores |
| Vitest + React Testing Library | Testing |
| Custom JWT auth (useAuth) | Authentication with refresh tokens |

## Page Structure

```
frontend/src/
├── app/                           # Next.js App Router pages
│   ├── (auth)/                    # Auth layout group
│   │   └── login/page.tsx         # Login page (registration via API)
│   ├── (dashboard)/               # Dashboard layout group
│   │   ├── page.tsx               # Main dashboard
│   │   ├── towers/page.tsx        # Tower list + map
│   │   ├── towers/[id]/page.tsx   # Tower detail + twin
│   │   ├── inspections/page.tsx   # Inspection queue
│   │   ├── missions/page.tsx      # Mission planner
│   │   ├── mission-planner/page.tsx # Mission design
│   │   ├── predictions/page.tsx   # RUL forecasts
│   │   ├── reports/page.tsx       # Report library
│   │   ├── settings/page.tsx      # User settings
│   │   ├── analytics/page.tsx     # Advanced analytics
│   │   ├── notifications/page.tsx # Notification center
│   │   ├── digital-twin/page.tsx  # Digital twin state view
│   │   └── mlops/page.tsx         # MLOps registry
│   ├── layout.tsx                 # Root layout
│   └── page.tsx                   # Landing page
├── components/                    # Reusable components
│   ├── ui/                        # Generic UI primitives
│   │   ├── LoadingSpinner.tsx
│   │   ├── EmptyState.tsx
│   │   ├── StatusBadge.tsx
│   │   ├── ErrorBoundary.tsx
│   │   └── PageHeader.tsx
│   ├── dashboard/                 # Dashboard widgets
│   │   ├── KpiCard.tsx
│   │   ├── HealthGauge.tsx
│   │   ├── TrendChart.tsx
│   │   └── MetricTile.tsx
│   ├── digital-twin/              # Twin state components
│   │   ├── TwinViewer.tsx
│   │   ├── TwinAssetExplorer.tsx
│   │   ├── DefectOverlay.tsx
│   │   └── ControlPanel.tsx
│   ├── inspections/              # Inspection components
│   │   ├── ImageViewer.tsx
│   │   ├── DefectList.tsx
│   │   └── InspectionTimeline.tsx
│   └── agents/                   # Agent status
│       ├── AgentCard.tsx
│       └── StatusDot.tsx
├── lib/                          # Shared utilities
│   ├── api/                      # API client (auto-generated)
│   ├── hooks/                    # React hooks
│   │   ├── useAuth.ts
│   │   ├── useTowers.ts
│   │   ├── useInspections.ts
│   │   ├── usePredictions.ts
│   │   └── useNotifications.ts
│   ├── utils/                    # Utility functions
│   └── types/                    # TypeScript type definitions
└── __tests__/                    # Test files
```

## State Management

- **Server State**: React Query (TanStack Query) for all API data — caching, refetching, optimistic updates
- **Auth State**: NextAuth.js session with JWT
- **UI State**: React useState / useReducer for local state
- **Real-time State**: WebSocket connection for digital twin sync

## Component Tree (Dashboard)

```mermaid
graph TD
    Layout --> Sidebar
    Layout --> Header
    Layout --> PageContent

    PageContent --> DashboardPage
    DashboardPage --> KpiRow
    DashboardPage --> ChartsRow
    DashboardPage --> RecentInspections

    KpiRow --> KpiCard[Towers Online]
    KpiRow --> KpiCard[Active Inspections]
    KpiRow --> KpiCard[Pending Defects]
    KpiRow --> KpiCard[Avg Health Score]

    ChartsRow --> TrendChart[Power Output]
    ChartsRow --> TrendChart[Defect Rate]
    ChartsRow --> HealthGauge[Fleet Health]

    RecentInspections --> DataTable
    DataTable --> StatusBadge
    DataTable --> LoadingSpinner
    DataTable --> EmptyState
```

## Digital Twin Viewer Architecture

```mermaid
graph TB
    TwinViewer --> TwinStateView
    TwinViewer --> ControlPanel

    TwinStateView --> towerModel
    TwinStateView --> DefectOverlay

    towerModel --> HealthBadge
    towerModel --> SensorReadings
    towerModel --> StatusIndicator

    ControlPanel --> ViewModeToggle
    ControlPanel --> LayerToggle
    ControlPanel --> TimeSlider
    ControlPanel --> AnnotationPanel

    DefectOverlay --> WebSocket[Real-time State]
    WebSocket --> DigitalTwinEngine

    subgraph "Real-time Sync"
        WebSocket --> StateManager
        StateManager --> HighlightManager
        StateManager --> ColorMapper
    end
```

## API Client

The frontend communicates with the backend via auto-generated TypeScript client:

```typescript
// Generated from OpenAPI schema
const api = new ApiClient({
  baseURL: process.env.NEXT_PUBLIC_API_URL,
  auth: () => getAccessToken(),
});

// Usage in components
const { data: towers, isLoading } = useQuery({
  queryKey: ['towers'],
  queryFn: () => api.towers.list({ status: 'active' }),
});
```
