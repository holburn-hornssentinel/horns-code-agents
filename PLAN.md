# Horns Code Agents - Implementation Plan

## Context

Two production-ready platforms need to be integrated into a single unified product at `/home/horns/horns-code-agents`:

**Ports** (non-standard to avoid conflicts):
- agents-api: **9476**
- dashboard (prod): **4847**
- dashboard (dev): **4848**

1. **Horns Agent Framework** (`/home/horns/ai-agents`) - Python FastAPI with 18 specialized testing agents, Playwright browser automation, Gemini AI enrichment, SSE streaming, CLI, full test suite (300+ tests)
2. **Workflow Dashboard** (`/home/horns/workflow-dashboard`) - Next.js 16 visual workflow builder with React Flow (2D), Three.js (3D), multi-model AI routing, MCP tools, Zustand state management, LanceDB vector memory

**Architecture**: Microservice - Python backend (testing engine) + Next.js frontend (primary UI) + Docker Compose orchestration. The Workflow Dashboard is the primary UI. Horns agents become first-class workflow nodes.

---

## Folder Structure

```
/home/horns/horns-code-agents/
├── README.md
├── CLAUDE.md
├── LICENSE
├── .gitignore
├── .env.example
├── docker-compose.yml              # Production orchestration
├── docker-compose.dev.yml          # Dev overrides (hot reload)
│
├── services/
│   ├── agents-api/                 # Python FastAPI backend
│   │   ├── Dockerfile
│   │   ├── Dockerfile.dev
│   │   ├── pyproject.toml
│   │   ├── horns_agents/
│   │   │   ├── __init__.py
│   │   │   ├── cli.py
│   │   │   ├── agents/            # All 18 agents (unchanged)
│   │   │   │   ├── __init__.py    # AGENT_REGISTRY
│   │   │   │   ├── security/
│   │   │   │   ├── accessibility/
│   │   │   │   ├── performance/
│   │   │   │   ├── api_contract/
│   │   │   │   ├── data_validation/
│   │   │   │   ├── dependency_risk/
│   │   │   │   ├── privacy_scanner/
│   │   │   │   ├── api_deprecation/
│   │   │   │   ├── drift_detector/
│   │   │   │   ├── cost_optimizer/
│   │   │   │   ├── visual_regression/
│   │   │   │   ├── compliance_auditor/
│   │   │   │   ├── incident_responder/
│   │   │   │   ├── chaos_engineer/
│   │   │   │   ├── ai_validator/
│   │   │   │   ├── source_code/
│   │   │   │   ├── secret_scanner/
│   │   │   │   └── iac_scanner/
│   │   │   ├── core/              # Core modules (unchanged)
│   │   │   │   ├── base_agent.py
│   │   │   │   ├── config.py
│   │   │   │   ├── scheduler.py
│   │   │   │   ├── browser.py
│   │   │   │   ├── http_client.py
│   │   │   │   ├── ai_engine.py
│   │   │   │   ├── discovery.py
│   │   │   │   ├── reporter.py
│   │   │   │   └── tool_runner.py
│   │   │   ├── integrations/
│   │   │   │   ├── github_actions.py
│   │   │   │   ├── slack.py
│   │   │   │   ├── jira.py        # NEW
│   │   │   │   └── webhook.py     # NEW
│   │   │   └── web/
│   │   │       ├── app.py         # REFACTORED: API-first (no HTMX)
│   │   │       ├── api_v1.py      # NEW: versioned REST router
│   │   │       ├── schemas.py     # NEW: Pydantic response models
│   │   │       └── middleware.py  # NEW: auth, CORS, rate limit
│   │   ├── templates/
│   │   │   └── report.html.j2
│   │   ├── tests/
│   │   │   ├── conftest.py
│   │   │   ├── test_agents/       # 18 test files
│   │   │   ├── test_core/         # 9 test files
│   │   │   ├── test_web/
│   │   │   │   ├── test_app.py
│   │   │   │   └── test_api_v1.py # NEW: API contract tests
│   │   │   ├── test_cli.py
│   │   │   └── test_integration.py
│   │   ├── reports/
│   │   └── baselines/
│   │
│   └── dashboard/                  # Next.js frontend
│       ├── Dockerfile
│       ├── Dockerfile.dev
│       ├── package.json
│       ├── package-lock.json
│       ├── tsconfig.json
│       ├── next.config.mjs        # UPDATED: CSP for agents-api
│       ├── tailwind.config.ts
│       ├── app/
│       │   ├── layout.tsx
│       │   ├── page.tsx
│       │   ├── builder/page.tsx
│       │   ├── agents/page.tsx
│       │   ├── memory/page.tsx
│       │   ├── settings/page.tsx
│       │   ├── tools/page.tsx
│       │   ├── qa/page.tsx
│       │   ├── scans/             # NEW: Horns scan UI
│       │   │   ├── page.tsx       # Scan history + launch
│       │   │   └── [scanId]/page.tsx  # Scan detail/results
│       │   ├── monitoring/        # NEW: Scheduled scans
│       │   │   └── page.tsx
│       │   └── api/
│       │       ├── horns/         # NEW: Proxy to agents-api
│       │       │   ├── scan/route.ts
│       │       │   ├── scan/[scanId]/route.ts
│       │       │   ├── scan/[scanId]/stream/route.ts
│       │       │   ├── agents/route.ts
│       │       │   ├── reports/route.ts
│       │       │   └── health/route.ts
│       │       ├── schedules/route.ts     # NEW
│       │       ├── smart-select/route.ts  # NEW
│       │       └── ... (existing routes)
│       ├── components/
│       │   ├── builder/
│       │   │   ├── HornsScanNode.tsx           # NEW
│       │   │   ├── HornsScanPropertyPanel.tsx  # NEW
│       │   │   ├── ScanResultsOverlay.tsx      # NEW
│       │   │   ├── NodePalette.tsx             # UPDATED
│       │   │   ├── PropertyPanel.tsx           # UPDATED
│       │   │   └── ... (existing)
│       │   ├── scans/             # NEW
│       │   │   ├── ScanForm.tsx
│       │   │   ├── ScanProgress.tsx
│       │   │   ├── ScanResults.tsx
│       │   │   ├── AgentCatalog.tsx
│       │   │   └── RemediationCard.tsx
│       │   ├── monitoring/        # NEW
│       │   │   ├── ScheduleManager.tsx
│       │   │   ├── TrendChart.tsx
│       │   │   └── AlertPanel.tsx
│       │   └── ... (existing)
│       ├── stores/
│       │   ├── builderStore.ts    # UPDATED: add horns_scan node
│       │   ├── hornsScanStore.ts  # NEW
│       │   ├── monitoringStore.ts # NEW
│       │   └── ... (existing)
│       ├── types/
│       │   ├── horns.ts           # NEW: Horns API types
│       │   ├── monitoring.ts      # NEW
│       │   └── ... (existing)
│       ├── lib/
│       │   ├── horns/             # NEW: Integration library
│       │   │   ├── client.ts      # HTTP client for agents-api
│       │   │   ├── sse-client.ts  # SSE stream consumer
│       │   │   ├── agent-metadata.ts  # Agent catalog + icons
│       │   │   └── smart-selector.ts  # Git diff -> agents
│       │   ├── hooks/
│       │   │   ├── useHornsScan.ts   # NEW
│       │   │   ├── useScanStream.ts  # NEW
│       │   │   └── ... (existing)
│       │   └── ... (existing)
│       ├── data/
│       │   ├── templates/
│       │   │   ├── horns-full-scan.json      # NEW
│       │   │   ├── horns-security.json       # NEW
│       │   │   ├── horns-compliance.json     # NEW
│       │   │   └── ... (existing 9 templates)
│       │   └── lancedb/
│       └── e2e/
│
├── shared/
│   └── api-contract/
│       └── openapi.yaml            # OpenAPI 3.1 spec
│
├── .github/
│   └── workflows/
│       ├── ci.yml
│       └── deploy.yml
│
└── docs/
    ├── architecture.md
    ├── api-reference.md
    └── deployment-guide.md
```

---

## Implementation Phases

### Phase 1: Scaffolding & Copy (Days 1-2)

**Step 1.1**: Initialize repository
```bash
mkdir -p /home/horns/horns-code-agents
cd /home/horns/horns-code-agents && git init
```
Create: `.gitignore`, `README.md`, `CLAUDE.md`, `LICENSE`, `.env.example`

**Step 1.2**: Copy FastAPI backend
- Copy `horns_agents/`, `tests/`, `pyproject.toml`, `Dockerfile`, `templates/`, `baselines/` from `/home/horns/ai-agents/` into `services/agents-api/`
- Clean `__pycache__` directories
- Import paths stay as `horns_agents.*` (package name unchanged)

**Step 1.3**: Copy Next.js dashboard
- Copy `app/`, `components/`, `lib/`, `stores/`, `types/`, `data/`, `e2e/`, `tests/` from `/home/horns/workflow-dashboard/` into `services/dashboard/`
- Copy config files: `package.json`, `package-lock.json`, `tsconfig.json`, `next.config.mjs`, `tailwind.config.ts`, `postcss.config.mjs`, `.eslintrc.json`, `Dockerfile`
- Exclude: `node_modules/`, `.next/`, `.git/`, `coverage/`

**Step 1.4**: Create Docker Compose (see below)

**Step 1.5**: Verify both services start independently

---

### Phase 2: API Contract & Integration Layer (Days 3-5)

**Step 2.1**: Refactor FastAPI to API-first design

**Modify**: `services/agents-api/horns_agents/web/app.py`
- Remove all HTML template routes (`/`, `/scan`, `/reports`, `/agents`)
- Remove HTMX endpoints (`/api/stats-html`, `/api/recent-scans`, `/api/agent-health`)
- Mount new `/api/v1` router
- Add `/health` endpoint
- Update CORS for dashboard origin

**Create**: `services/agents-api/horns_agents/web/api_v1.py`
```python
from fastapi import APIRouter, Depends, HTTPException
from horns_agents.web.schemas import *
from horns_agents.web.middleware import require_api_key

router = APIRouter(prefix="/api/v1", dependencies=[Depends(require_api_key)])

@router.get("/health")
@router.get("/agents", response_model=AgentListResponse)
@router.post("/scans", response_model=ScanCreateResponse, status_code=201)
@router.get("/scans", response_model=ScanListResponse)
@router.get("/scans/{scan_id}", response_model=ScanStatusResponse)
@router.get("/scans/{scan_id}/stream")  # SSE
@router.get("/reports/{scan_id}", response_model=ReportResponse)
@router.delete("/scans/{scan_id}")  # Cancel scan
```

**Create**: `services/agents-api/horns_agents/web/schemas.py`
- Pydantic models matching the API contract below

**Create**: `services/agents-api/horns_agents/web/middleware.py`
- API key auth via `X-API-Key` header
- Rate limiting for scan creation

**Step 2.2**: Build Next.js integration client

**Create**: `services/dashboard/lib/horns/client.ts`
```typescript
// Typed HTTP client for agents-api
const AGENTS_API_URL = process.env.HORNS_API_URL || 'http://agents-api:9476';
const API_KEY = process.env.HORNS_API_KEY || '';

export async function triggerScan(params: ScanParams): Promise<ScanCreateResponse>
export async function getScanStatus(scanId: string): Promise<ScanStatusResponse>
export async function listAgents(): Promise<AgentInfo[]>
export async function listScans(params?: ListParams): Promise<ScanListResponse>
export async function getReport(scanId: string): Promise<ReportResponse>
```

**Create**: `services/dashboard/lib/horns/sse-client.ts`
```typescript
// SSE stream consumer for scan progress
export function createScanStream(scanId: string): EventSource
```

**Create**: `services/dashboard/types/horns.ts`
```typescript
export interface HornsScanNodeData extends Record<string, unknown> {
  label: string;
  type: 'horns_scan';
  targetUrl: string;
  targetPath?: string;
  selectedAgents: string[];
  failOnErrors: boolean;
  reportFormat: 'json' | 'html';
  scanTimeout: number;
  scanId?: string;
  scanStatus?: 'idle' | 'running' | 'completed' | 'failed';
  scanResults?: ScanSummary;
}

export interface ScanSummary { total: number; passed: number; failed: number; warnings: number; }
export interface AgentInfo { name: string; displayName: string; description: string; tier: number; type: 'browser' | 'http' | 'local'; }
export interface ScanResult { scanId: string; status: string; progress: number; currentAgent?: string; agentStatuses: Record<string, string>; agentResults: Record<string, AgentResult>; summary?: ScanSummary; }
export interface TestResultItem { name: string; verdict: 'pass' | 'fail' | 'skip' | 'warning'; details: string; remediation?: RemediationInfo; }
export interface RemediationInfo { description: string; severity: string; effort: string; isAutoFixable: boolean; cweId?: string; owaspRef?: string; fixSnippet?: string; references: string[]; }
```

**Step 2.3**: Build Next.js proxy routes

**Create**: `services/dashboard/app/api/horns/scan/route.ts` - POST (trigger) + GET (list)
**Create**: `services/dashboard/app/api/horns/scan/[scanId]/route.ts` - GET status
**Create**: `services/dashboard/app/api/horns/scan/[scanId]/stream/route.ts` - SSE proxy
**Create**: `services/dashboard/app/api/horns/agents/route.ts` - Agent catalog
**Create**: `services/dashboard/app/api/horns/health/route.ts` - Health check

All proxies add `X-API-Key` header server-side (never exposed to browser).

**Step 2.4**: Update `next.config.mjs`
- Add `http://agents-api:9476` and `http://localhost:9476` to CSP `connect-src`
- Add `HORNS_API_URL` env variable

---

### Phase 3: Workflow Builder Integration (Days 6-9)

**Step 3.1**: Extend node type system

**Modify**: `services/dashboard/stores/builderStore.ts`
- Line 6: `export type NodeType = 'agent' | 'tool' | 'condition' | 'loop' | 'parallel' | 'start' | 'end' | 'horns_scan';`
- Update `addNode` to handle `horns_scan` default data

**Step 3.2**: Create scan node component

**Create**: `services/dashboard/components/builder/HornsScanNode.tsx`
- Stag/antler icon + label header
- Target URL badge
- Agent count badge ("3 agents selected")
- Status indicator: idle (gray), running (animated blue), passed (green), failed (red)
- Color scheme: `border-amber-500 bg-amber-500/10`

**Step 3.3**: Update NodePalette

**Modify**: `services/dashboard/components/builder/NodePalette.tsx`
- Add "Testing" section after existing nodes:
  - "Security Scan" (Shield icon, `horns_scan` with `selectedAgents: ['security']`)
  - "Accessibility Audit" (Eye icon, `selectedAgents: ['accessibility']`)
  - "Performance Check" (Gauge icon, `selectedAgents: ['performance']`)
  - "Full Horns Scan" (Activity icon, all 18 agents)
  - "Custom Scan" (ScanLine icon, empty agent selection)

**Step 3.4**: Create property panel for scan nodes

**Create**: `services/dashboard/components/builder/HornsScanPropertyPanel.tsx`
- Target URL input
- Agent multi-select (checkboxes grouped by tier)
- Report format dropdown
- Fail-on-errors toggle
- "Test Now" button for ad-hoc execution

**Modify**: `services/dashboard/components/builder/PropertyPanel.tsx`
- Add `case 'horns_scan':` to render `HornsScanPropertyPanel`

**Step 3.5**: Update Vibe Code generator

**Modify**: `services/dashboard/app/api/vibe/generate/route.ts`
- Add `horns_scan` to system prompt with field documentation
- Add examples: "scan example.com for security" -> `horns_scan` node

**Step 3.6**: Create workflow templates

**Create**: `services/dashboard/data/templates/horns-full-scan.json`
- Start -> Horns Full Scan -> Condition (passed?) -> End / Alert

**Create**: `services/dashboard/data/templates/horns-security.json`
- Start -> Security Scan -> Compliance Audit -> Reviewer Agent -> End

**Create**: `services/dashboard/data/templates/horns-compliance.json`
- Start -> Parallel(Security, Privacy, Compliance) -> Reviewer -> End

---

### Phase 4: Scan UI & Results (Days 10-13)

**Create**: `services/dashboard/app/scans/page.tsx` - Scan launch + history
**Create**: `services/dashboard/app/scans/[scanId]/page.tsx` - Detail + results
**Create**: `services/dashboard/components/scans/ScanForm.tsx` - Target + agent picker
**Create**: `services/dashboard/components/scans/ScanProgress.tsx` - Live SSE per-agent bars
**Create**: `services/dashboard/components/scans/ScanResults.tsx` - Results cards + remediation
**Create**: `services/dashboard/components/scans/AgentCatalog.tsx` - Browse 18 agents
**Create**: `services/dashboard/components/scans/RemediationCard.tsx` - Severity + CWE + fix
**Create**: `services/dashboard/stores/hornsScanStore.ts` - Zustand scan state
**Create**: `services/dashboard/lib/hooks/useHornsScan.ts` - Scan lifecycle hook
**Create**: `services/dashboard/lib/hooks/useScanStream.ts` - SSE EventSource hook

---

### Phase 5: Market-Driven Features (Days 14-20)

**P0 - Smart Test Selection**
- Create `services/dashboard/lib/horns/smart-selector.ts`
  - Maps file patterns to agents: `*.tf` -> iac_scanner, `package.json` -> dependency_risk, `*.html` -> accessibility, etc.
- Create `services/dashboard/app/api/smart-select/route.ts`
  - Accepts git diff, returns recommended agent subset
- Add "Auto-detect from git diff" button to ScanForm

**P0 - Continuous Monitoring**
- Create `services/dashboard/app/monitoring/page.tsx`
- Create `services/dashboard/stores/monitoringStore.ts`
- Create `services/dashboard/app/api/schedules/route.ts` - CRUD for recurring scans
- Create `services/dashboard/components/monitoring/ScheduleManager.tsx`
- Create `services/dashboard/components/monitoring/TrendChart.tsx`

**P1 - Jira Integration**
- Create `services/agents-api/horns_agents/integrations/jira.py`
  - `create_issue(finding, project_key)` - creates JIRA issue from failed test
  - Maps severity to JIRA priority
  - Env: `HORNS_JIRA_URL`, `HORNS_JIRA_TOKEN`, `HORNS_JIRA_PROJECT`

**P1 - Slack Rich Notifications**
- Update `services/agents-api/horns_agents/integrations/slack.py`
  - Block Kit messages with scan summary
  - Thread replies for agent results
  - Failure alerts with remediation

**P1 - OWASP LLM Top 10**
- Enhance `services/agents-api/horns_agents/agents/ai_validator/agent.py`
  - LLM01: Prompt injection test cases (direct, indirect, role-play)
  - LLM02: Insecure output handling checks
  - LLM06: Sensitive information disclosure tests

---

## API Contract

### Base URL
- Docker internal: `http://agents-api:9476`
- External: `http://localhost:9476`
- Auth: `X-API-Key` header (server-side only, never in browser)

### Endpoints

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/api/v1/health` | Service health + capability check |
| GET | `/api/v1/agents` | List all 18 agents with metadata |
| POST | `/api/v1/scans` | Trigger new scan |
| GET | `/api/v1/scans` | List scans (paginated) |
| GET | `/api/v1/scans/{id}` | Scan status + progress |
| GET | `/api/v1/scans/{id}/stream` | SSE live progress |
| GET | `/api/v1/reports/{id}` | Full report with results |
| DELETE | `/api/v1/scans/{id}` | Cancel running scan |

### SSE Events (`/api/v1/scans/{id}/stream`)
- `agent_started` - `{ agent, index, total }`
- `agent_completed` - `{ agent, results: { passed, failed, warnings } }`
- `agent_failed` - `{ agent, error }`
- `progress` - `{ scanId, status, progress, currentAgent, agentStatuses }`
- `scan_completed` - `{ scanId, summary, reportUrl }`
- `scan_failed` - `{ scanId, error }`
- `heartbeat` - `{ timestamp }`

---

## Docker Compose

### `docker-compose.yml`
```yaml
services:
  agents-api:
    build:
      context: ./services/agents-api
      target: production
    container_name: horns-agents-api
    env_file: [.env]
    environment:
      HORNS_BROWSER_HEADLESS: "true"
    ports: ["9476:9476"]
    volumes:
      - agents-reports:/app/reports
      - agents-baselines:/app/baselines
    networks: [horns-network]
    extra_hosts: ["host.docker.internal:host-gateway"]
    security_opt: [seccomp:unconfined]
    shm_size: 2gb
    healthcheck:
      test: ["CMD", "python", "-c", "import httpx; r=httpx.get('http://localhost:9476/api/v1/health'); assert r.status_code==200"]
      interval: 30s
      timeout: 10s
      retries: 3
      start_period: 15s
    restart: unless-stopped

  dashboard:
    build:
      context: ./services/dashboard
      target: runner
    container_name: horns-dashboard
    env_file: [.env]
    environment:
      NODE_ENV: production
      HORNS_API_URL: http://agents-api:9476
    ports: ["4847:4847"]
    volumes: [dashboard-data:/app/data]
    networks: [horns-network]
    depends_on:
      agents-api: { condition: service_healthy }
    healthcheck:
      test: ["CMD", "wget", "--spider", "-q", "http://localhost:4847/"]
      interval: 30s
      timeout: 5s
      retries: 3
    restart: unless-stopped

volumes:
  agents-reports:
  agents-baselines:
  dashboard-data:

networks:
  horns-network:
    driver: bridge
```

### `docker-compose.dev.yml`
```yaml
services:
  agents-api:
    build: { target: dev }
    volumes:
      - ./services/agents-api/horns_agents:/app/horns_agents
      - ./services/agents-api/tests:/app/tests
    command: python -m uvicorn horns_agents.web.app:app --host 0.0.0.0 --port 9476 --reload

  dashboard:
    build: { dockerfile: Dockerfile.dev }
    environment: { NODE_ENV: development, HORNS_API_URL: "http://agents-api:9476" }
    ports: ["4848:4848"]
    volumes:
      - ./services/dashboard/app:/app/app
      - ./services/dashboard/components:/app/components
      - ./services/dashboard/lib:/app/lib
      - ./services/dashboard/stores:/app/stores
      - ./services/dashboard/types:/app/types
      - /app/node_modules
      - /app/.next
    command: npm run dev
```

---

## Key Files to Modify (Existing Code)

| File | Change |
|------|--------|
| `services/agents-api/horns_agents/web/app.py` | Remove HTML/HTMX routes, mount `/api/v1` router, add health endpoint |
| `services/dashboard/stores/builderStore.ts:6` | Add `'horns_scan'` to `NodeType` union |
| `services/dashboard/components/builder/NodePalette.tsx` | Add "Testing" section with 5 Horns scan node entries |
| `services/dashboard/components/builder/PropertyPanel.tsx` | Add `horns_scan` case dispatching to `HornsScanPropertyPanel` |
| `services/dashboard/next.config.mjs:33` | Add agents-api URLs to CSP `connect-src` |
| `services/dashboard/app/api/vibe/generate/route.ts` | Add `horns_scan` to system prompt |
| `services/agents-api/horns_agents/integrations/slack.py` | Upgrade to Block Kit messages |
| `services/agents-api/horns_agents/agents/ai_validator/agent.py` | Add OWASP LLM Top 10 tests |

---

## Verification

### Unit Tests
```bash
# Python backend (300+ existing tests)
docker compose run --rm agents-api pytest --tb=short -q

# TypeScript type check
docker compose run --rm dashboard npm run type-check
```

### API Contract Tests
```bash
# New API v1 endpoint tests
docker compose run --rm agents-api pytest tests/test_web/test_api_v1.py -v
```

### Integration Tests
```bash
# Start both services
docker compose up -d

# Verify health
curl http://localhost:9476/api/v1/health
curl http://localhost:4847/

# Trigger scan via API
curl -X POST http://localhost:9476/api/v1/scans \
  -H "X-API-Key: $HORNS_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"target_url":"https://example.com","agents":["security"]}'

# Verify dashboard proxy works
curl http://localhost:4847/api/horns/health
```

### E2E Tests
```bash
# Playwright e2e against full stack
docker compose run --rm dashboard npx playwright test e2e/
```

### Workflow Builder Test
1. Open `http://localhost:4847/builder`
2. Drag "Security Scan" from Testing palette
3. Configure target URL in property panel
4. Connect Start -> Security Scan -> End
5. Execute workflow and verify SSE streaming

---

## Environment Variables (`.env.example`)

```bash
# API Security
HORNS_API_KEY=generate-a-secure-key-here

# Horns Agent Framework (FastAPI)
HORNS_GEMINI_API_KEY=
HORNS_AI_ENABLED=true
HORNS_AI_MODEL=gemini-2.0-flash-exp
HORNS_BROWSER_HEADLESS=true
HORNS_TARGET_TIMEOUT=10000
HORNS_REPORT_FORMAT=json

# Workflow Dashboard (Next.js)
ANTHROPIC_API_KEY=
GEMINI_API_KEY=
HORNS_API_URL=http://agents-api:9476
AUTH_MODE=dev-bypass

# Integrations (Optional)
HORNS_GITHUB_TOKEN=
HORNS_SLACK_WEBHOOK_URL=
HORNS_JIRA_URL=
HORNS_JIRA_TOKEN=
HORNS_JIRA_PROJECT=
```
